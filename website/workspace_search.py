"""Local, cited retrieval for a single authorized workspace knowledge base."""

import hashlib
import io
import json
import math
import re
import subprocess
import unicodedata
from collections import Counter
from itertools import groupby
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

from imaging.workshop_ml import private_pdf

from . import envelope, workspace_embeddings, workspace_synthesis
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


def object_key(doc, suffix="txt"):
    return f"hospitals/{doc.base.tenant_id}/{doc.pk}/knowledge-{doc.base_id.hex}.{suffix}"


def unseal(doc, sealed, suffix):
    plain = io.BytesIO()
    try:
        envelope.unseal(object_key(doc, suffix), io.BytesIO(bytes(sealed)), plain)
    except KEY_ERRORS as exc:
        raise SourceUnavailable from exc
    return plain.getvalue()


def read_document(doc):
    plain = unseal(doc, doc.sealed, "txt")
    if doc.pdf_version:
        return json.loads(plain)
    return list(paragraphs(plain.decode("utf-8")))


def seal(doc, raw, suffix):
    target = io.BytesIO()
    try:
        envelope.seal(object_key(doc, suffix), io.BytesIO(raw), target)
    except KEY_ERRORS as exc:
        raise SourceUnavailable from exc
    return target.getvalue()


def store_passages(doc, entries):
    key = bytes(doc.base.search_key)
    KnowledgePassage.objects.bulk_create(
        [
            KnowledgePassage(
                document=doc, ordinal=i, page=page, terms=features(doc.title + " " + part, key)[0]
            )
            for i, (page, part) in enumerate(entries, 1)
        ]
    )


@transaction.atomic
def store_document(base, title, body):
    base = get_object_or_404(KnowledgeBase.objects.select_for_update(), pk=base.pk)
    doc = KnowledgeDocument(base=base, title=title)
    doc.sealed = seal(doc, body.encode("utf-8"), "txt")
    doc.save()
    store_passages(doc, ((None, part) for part in paragraphs(body)))
    return doc


MAX_PDF_BYTES = private_pdf.MAX_PDF_BYTES


class InvalidPDF(ValueError):
    """The supplied PDF has no usable text or exceeds the bounded extractor."""


def pdf_passages(raw):
    if not raw.startswith(b"%PDF-") or len(raw) > MAX_PDF_BYTES:
        raise InvalidPDF
    try:
        if settings.WORKSPACE_PDF_SOCKET:
            result = private_pdf.request(settings.WORKSPACE_PDF_SOCKET, raw)
        else:
            result = private_pdf.extract(raw)
        rows = json.loads(result)["passages"]
        if not isinstance(rows, list) or not all(
            isinstance(row, list)
            and len(row) == 3
            and type(row[0]) is int
            and 1 <= row[0] <= 400
            and type(row[1]) is int
            and row[1] >= 0
            and isinstance(row[2], str)
            and len(row[2]) <= 1200
            for row in rows
        ):
            raise ValueError("Invalid PDF passages")
    except OSError as exc:
        raise SourceUnavailable from exc
    except (ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        raise InvalidPDF from exc
    # PDFium splits each normalized page into fixed-length chunks. Rejoin it before
    # applying the workspace's word boundaries, keeping each passage on one physical page.
    entries = [
        (page, part)
        for page, chunks in groupby(rows, key=lambda row: row[0])
        for part in paragraphs("".join(row[2] for row in chunks))
    ]
    if not entries:
        raise InvalidPDF
    return entries


@transaction.atomic
def store_pdf(base, title, raw, entries, previous_id):
    base = get_object_or_404(KnowledgeBase.objects.select_for_update(), pk=base.pk)
    doc = KnowledgeDocument(base=base, title=title, pdf_version=1)
    doc.pdf_sha256 = hashlib.sha256(raw).hexdigest()
    doc.pdf_series = doc.pk
    if previous_id:
        previous = get_object_or_404(
            base.documents.select_for_update().defer("sealed", "sealed_pdf"),
            pk=previous_id,
            withdrawn=False,
            pdf_version__gt=0,
        )
        if previous.superseded:
            return get_object_or_404(
                base.documents,
                pdf_series=previous.pdf_series,
                superseded=False,
                withdrawn=False,
                pdf_sha256=doc.pdf_sha256,
            )
        if previous.pdf_sha256 == doc.pdf_sha256:
            return previous
        doc.pdf_series = previous.pdf_series
        doc.pdf_version = previous.pdf_version + 1
        previous.superseded = True
        previous.indexed = False
        previous.embedding_indexed = False
        previous.save(update_fields=["superseded", "indexed", "embedding_indexed"])
    else:
        duplicate = (
            base.documents.filter(
                title=title, pdf_sha256=doc.pdf_sha256, superseded=False, withdrawn=False
            )
            .defer("sealed", "sealed_pdf")
            .first()
        )
        if duplicate:
            return duplicate
    doc.sealed_pdf = seal(doc, raw, "pdf")
    doc.sealed = seal(doc, json.dumps([text for _, text in entries]).encode("utf-8"), "txt")
    doc.save()
    store_passages(doc, entries)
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
        .defer("sealed_pdf")
        .filter(pk=pk)
        .first()
    )
    if doc is None:
        return True
    needs_embedding = (
        bool(settings.WORKSPACE_EMBEDDING_URL) and not doc.embedding_indexed and not doc.superseded
    )
    if not doc.withdrawn and doc.indexed and not needs_embedding:
        return True
    if not settings.WORKSPACE_QDRANT_URL:
        return False
    try:
        with vector_client() as api:
            if doc.withdrawn or doc.superseded:
                for collection in (settings.WORKSPACE_VECTOR_COLLECTION, embedding_collection()):
                    reply = api.post(
                        "/collections/" + collection + "/points/delete",
                        params={"wait": "true"},
                        json={"filter": point_filter(doc.base, doc.pk)},
                    )
                    if reply.status_code != 404:
                        reply.raise_for_status()
                if doc.withdrawn:
                    doc.delete()
                else:
                    doc.indexed = True
                    doc.save(update_fields=["indexed"])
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
                dense = workspace_embeddings.encode(
                    texts, key, timeout=settings.WORKSPACE_EMBEDDING_INDEX_TIMEOUT
                )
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
    base = KnowledgeBase.objects.select_for_update().get(pk=doc.base_id)
    sources = (
        base.documents.filter(pdf_series=doc.pdf_series)
        if doc.pdf_series
        else base.documents.filter(pk=doc.pk)
    )
    ids = list(sources.values_list("pk", flat=True))
    sources.update(
        withdrawn=True,
        indexed=False,
        embedding_indexed=False,
        title="",
        sealed=b"",
        sealed_pdf=None,
        pdf_sha256="",
    )
    KnowledgePassage.objects.filter(document_id__in=ids).delete()
    return ids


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
        [vector] = workspace_embeddings.encode(
            [query], bytes(base.search_key), timeout=settings.WORKSPACE_EMBEDDING_QUERY_TIMEOUT
        )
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
        document__base__in=allowed, document__withdrawn=False, document__superseded=False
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
    rows = (
        passages.filter(pk__in=scores)
        .select_related("document__base")
        .defer("document__sealed", "document__sealed_pdf")
        .in_bulk()
    )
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
                "page": passage.page,
                "version": doc.pdf_version,
                "sha256": doc.pdf_sha256,
                "text": documents[doc.pk][passage.ordinal - 1],
            }
        )
        if len(citations) == 5:
            break
    statements = extract_answer(citations, query)
    return {
        "base": base,
        "statements": statements,
        "synthesis": workspace_synthesis.summarize(statements),
        "citations": citations,
        "vectors_ready": ready or bool(embedding_ready),
        "embedding_ready": embedding_ready,
    }
