"""Local, cited retrieval for a single authorized workspace knowledge base."""

import hashlib
import io
import math
import re
import unicodedata
from collections import Counter
from uuid import UUID

import httpx
from botocore.exceptions import BotoCoreError, ClientError
from cryptography.exceptions import InvalidTag
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models, transaction
from django.db.models import Q
from django.db.models.expressions import RawSQL
from django.shortcuts import get_object_or_404

from . import envelope, workspace_embeddings
from .models import KnowledgeBase, KnowledgeDocument, KnowledgePassage

KEY_ERRORS = (
    KeyError,
    ValueError,
    InvalidTag,
    OSError,
    BotoCoreError,
    ClientError,
    ImproperlyConfigured,
)


class SourceUnavailable(Exception):
    """Institutional key or sealed research text could not be verified."""


VECTOR_ERRORS = (httpx.HTTPError, httpx.InvalidURL, ValueError, TypeError, KeyError, OverflowError)


def visible_bases(tenant, user):
    return (
        KnowledgeBase.objects.filter(tenant=tenant, tenant__user_set=user)
        .filter(Q(scope="tenant") | Q(owner=user) | Q(scope="group", members=user))
        .distinct()
        .order_by("name", "id")
    )


def can_manage(base, user, tenant):
    return user.pk == (tenant.owner_id if base.scope == "tenant" else base.owner_id)


def paragraphs(text):
    """Keep verbatim spans with stable ordinal citations and bounded lengths."""
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        remaining = paragraph.strip()
        while remaining:
            end = min(len(remaining), 850)
            if end < len(remaining):
                boundary = remaining.rfind(" ", 0, end + 1)
                if boundary > 0:
                    end = boundary
            yield remaining[:end]
            remaining = remaining[end:].lstrip()


def word_features(text):
    words = set(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))
    trigrams: Counter[str] = Counter()
    for word in words:
        padded = "^" + word + "$"
        trigrams.update(padded[i : i + 3] for i in range(len(padded) - 2))
    return words, trigrams


def features(text, key):
    words, trigrams = word_features(text)
    term_ids = {
        hashlib.blake2b(word.encode(), key=key, person=b"aimer-word", digest_size=16).hexdigest()
        for word in words
    }
    grams: Counter[int] = Counter()
    for token, count in trigrams.items():
        gram = hashlib.blake2b(token.encode(), key=key, person=b"aimer-trigram", digest_size=4)
        grams[int.from_bytes(gram.digest())] += count
    indices = sorted(grams)
    length = math.sqrt(sum(n * n for n in grams.values()))
    return sorted(term_ids), {"indices": indices, "values": [grams[i] / length for i in indices]}


def object_key(doc):
    return f"hospitals/{doc.base.tenant_id}/{doc.pk}/knowledge-{doc.base_id.hex}.txt"


def read_document(doc):
    plain = io.BytesIO()
    try:
        envelope.unseal(object_key(doc), io.BytesIO(bytes(doc.sealed)), plain)
    except KEY_ERRORS as exc:
        raise SourceUnavailable from exc
    return list(paragraphs(plain.getvalue().decode("utf-8")))


@transaction.atomic
def store_document(base, title, body):
    base = get_object_or_404(KnowledgeBase.objects.select_for_update(), pk=base.pk)
    doc = KnowledgeDocument(base=base, title=title)
    target = io.BytesIO()
    try:
        envelope.seal(object_key(doc), io.BytesIO(body.encode("utf-8")), target)
    except KEY_ERRORS as exc:
        raise SourceUnavailable from exc
    doc.sealed = target.getvalue()
    doc.save()
    KnowledgePassage.objects.bulk_create(
        [
            KnowledgePassage(
                document=doc,
                ordinal=i,
                terms=features(title + " " + part, bytes(base.search_key))[0],
            )
            for i, part in enumerate(paragraphs(body), 1)
        ]
    )
    return doc


def vector_client():
    return httpx.Client(
        base_url=settings.WORKSPACE_QDRANT_URL,
        headers={"api-key": settings.WORKSPACE_QDRANT_KEY},
        timeout=5,
        trust_env=False,
    )


def point_filter(base, document=None):
    fields = {"tenant": str(base.tenant_id), "base": str(base.pk)}
    if document:
        fields["document"] = str(document)
    return {"must": [{"key": k, "match": {"value": v}} for k, v in fields.items()]}


def embedding_collection():
    return settings.WORKSPACE_VECTOR_COLLECTION + "_bge_m3_v1"


def upsert_points(api, collection, schema, points):
    if not points:
        return
    path = "/collections/" + collection
    reply = api.get(path)
    if reply.status_code == 404:
        reply = api.put(path, json=schema)
        if reply.status_code != 409:
            reply.raise_for_status()
    else:
        reply.raise_for_status()
    api.put(path + "/points", params={"wait": "true"}, json={"points": points}).raise_for_status()


@transaction.atomic
def sync_document(pk, *, new_parts=None):
    """Serialize index and withdrawal for one immutable source. Safe to retry."""
    doc = (
        KnowledgeDocument.objects.select_for_update(of=("self",))
        .select_related("base")
        .filter(pk=pk)
        .first()
    )
    if doc is None:
        return True
    needs_embedding = bool(settings.WORKSPACE_EMBEDDING_URL) and not doc.embedding_indexed
    if not doc.withdrawn and doc.indexed and not needs_embedding:
        return True
    if not settings.WORKSPACE_QDRANT_URL:
        return False
    try:
        with vector_client() as api:
            if doc.withdrawn:
                for collection in (settings.WORKSPACE_VECTOR_COLLECTION, embedding_collection()):
                    reply = api.post(
                        "/collections/" + collection + "/points/delete",
                        params={"wait": "true"},
                        json={"filter": point_filter(doc.base, doc.pk)},
                    )
                    if reply.status_code != 404:
                        reply.raise_for_status()
                doc.delete()
                return True
            parts = read_document(doc) if new_parts is None else new_parts
            passages = list(doc.passages.order_by("ordinal"))
            texts = [doc.title + " " + parts[p.ordinal - 1] for p in passages]
            key = bytes(doc.base.search_key)
            scope = {
                "tenant": str(doc.base.tenant_id),
                "base": str(doc.base_id),
                "document": str(doc.pk),
            }
            points = [{"id": str(p.pk), "payload": scope} for p in passages]
            if not doc.indexed:
                sparse = [features(text, key)[1] for text in texts]
                upsert_points(
                    api,
                    settings.WORKSPACE_VECTOR_COLLECTION,
                    {"vectors": {}, "sparse_vectors": {"subwords": {}}},
                    [
                        {**p, "vector": {"subwords": v}}
                        for p, v in zip(points, sparse, strict=True)
                        if v["indices"]
                    ],
                )
                doc.indexed = True
                doc.save(update_fields=["indexed"])
            if needs_embedding:
                dense = workspace_embeddings.encode(texts, key) if texts else []
                upsert_points(
                    api,
                    embedding_collection(),
                    {
                        "vectors": {
                            "semantic": {
                                "size": workspace_embeddings.DIMENSIONS,
                                "distance": "Cosine",
                            }
                        }
                    },
                    [{**p, "vector": {"semantic": v}} for p, v in zip(points, dense, strict=True)],
                )
                doc.embedding_indexed = True
                doc.save(update_fields=["embedding_indexed"])
            return True
    except VECTOR_ERRORS:
        return False


@transaction.atomic
def withdraw(doc):
    locked = KnowledgeDocument.objects.select_for_update().get(pk=doc.pk)
    locked.withdrawn = True
    locked.indexed = False
    locked.embedding_indexed = False
    locked.title = ""
    locked.sealed = b""
    locked.save()
    locked.passages.all().delete()


def ranked_points(base, collection, using, vector, threshold):
    try:
        with vector_client() as api:
            reply = api.post(
                "/collections/" + collection + "/points/query",
                json={
                    "query": vector,
                    "using": using,
                    "filter": point_filter(base),
                    "limit": 24,
                    "score_threshold": threshold,
                    "with_payload": False,
                },
            )
            if reply.status_code == 404:
                return [], False
            reply.raise_for_status()
            return [UUID(str(p["id"])) for p in reply.json()["result"]["points"]], True
    except VECTOR_ERRORS:
        return [], False


def nearest(base, vector):
    if not settings.WORKSPACE_QDRANT_URL or not vector["indices"]:
        return [], False
    return ranked_points(base, settings.WORKSPACE_VECTOR_COLLECTION, "subwords", vector, 0.18)


def semantic_nearest(base, query):
    try:
        [vector] = workspace_embeddings.encode([query], bytes(base.search_key))
    except VECTOR_ERRORS:
        return [], False
    return ranked_points(base, embedding_collection(), "semantic", vector, 0.50)


def extract_answer(citations, query):
    """Choose exact sentences from the authorized passages, with a source for each."""
    words, query_grams = word_features(query)

    def relevance(sentence):
        terms, grams = word_features(sentence)
        # The query norm is constant when comparing these sentence cosine scores.
        norm = math.sqrt(sum(n * n for n in grams.values()))
        similarity = sum(n * query_grams[g] for g, n in grams.items()) / norm if norm else 0
        return len(words & terms), similarity

    statements = []
    seen = set()
    for citation in citations:
        sentences = re.split(r"(?<=[.!?])\s+|\n+", citation["text"])
        scored = [(relevance(sentence), sentence) for sentence in sentences if sentence.strip()]
        if scored:
            overlap, sentence = max(scored, key=lambda pair: pair[0])
            if sentence not in seen:
                statements.append((overlap, {**citation, "text": sentence}))
                seen.add(sentence)
    statements.sort(key=lambda item: item[0], reverse=True)
    return [result for _, result in statements[:3]]


def retrieve(tenant, user, base_id, query):
    allowed = visible_bases(tenant, user).filter(pk=base_id)
    base = get_object_or_404(allowed)
    terms, vector = features(query, bytes(base.search_key))
    passages = KnowledgePassage.objects.filter(
        document__base__in=allowed, document__withdrawn=False
    )
    lexical = (
        passages.filter(terms__overlap=terms)
        .annotate(
            overlap=RawSQL(
                "(SELECT count(*) FROM unnest(terms) AS t WHERE t = ANY(%s::varchar[]))",
                [terms],
                output_field=models.IntegerField(),
            )
        )
        .order_by("-overlap", "id")
        .values_list("pk", flat=True)[:24]
    )
    vectors, ready = nearest(base, vector)
    semantic = []
    embedding_ready = None
    if settings.WORKSPACE_EMBEDDING_URL and settings.WORKSPACE_QDRANT_URL:
        embedding_ready = False
        if terms and passages.filter(document__embedding_indexed=True).exists():
            semantic, embedding_ready = semantic_nearest(base, query)
    scores: dict[UUID, float] = {}
    for ranking in (list(lexical), vectors, semantic):
        for rank, point in enumerate(ranking, 1):
            scores[point] = scores.get(point, 0.0) + 1 / (60 + rank)
    rows = passages.filter(pk__in=scores).select_related("document__base").in_bulk()
    documents, citations = {}, []
    for point in sorted(scores, key=scores.__getitem__, reverse=True):
        if point not in rows:
            continue
        passage = rows[point]
        doc = passage.document
        if doc.pk not in documents:
            documents[doc.pk] = read_document(doc)
        citations.append(
            {
                "document": doc.pk,
                "title": doc.title,
                "ordinal": passage.ordinal,
                "text": documents[doc.pk][passage.ordinal - 1],
            }
        )
        if len(citations) == 5:
            break
    return {
        "base": base,
        "statements": extract_answer(citations, query),
        "citations": citations,
        "vectors_ready": ready or bool(embedding_ready),
        "embedding_ready": embedding_ready,
    }
