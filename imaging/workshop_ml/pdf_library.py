"""Durable article PDFs, versioned passage vectors and a local hybrid reading list."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from uuid import NAMESPACE_URL, uuid5

import boto3
import httpx
from botocore.config import Config
from botocore.exceptions import ClientError
from psycopg.types.json import Jsonb

from . import evidence, retrieval, terminology, vectors
from .article_sources import ARXIV, MAX_PDF, PMC, VERSION
from .catalog import publication_url
from .pdf_evidence import SECTION_KEYWORDS, section_changes
from .request_budget import remaining_timeout


def storage():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["LITERATURE_OBJECT_ENDPOINT"],
        region_name="us-east-1",
        aws_access_key_id=os.environ["LITERATURE_OBJECT_ACCESS_KEY"],
        aws_secret_access_key=os.environ["LITERATURE_OBJECT_SECRET_KEY"],
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=5,
            read_timeout=30,
        ),
    )


def bucket():
    return os.getenv("LITERATURE_OBJECT_BUCKET", "aimer-literature")


def store_pdf(raw):
    digest = hashlib.sha256(raw).hexdigest()
    store = storage()
    try:
        store.head_bucket(Bucket=bucket())
    except ClientError as error:
        if str(error.response["Error"]["Code"]) not in {"404", "NoSuchBucket"}:
            raise
        try:
            store.create_bucket(Bucket=bucket())
        except ClientError as create_error:
            if create_error.response["Error"]["Code"] != "BucketAlreadyOwnedByYou":
                raise
    store.put_object(
        Bucket=bucket(), Key=f"pdf/{digest}.pdf", Body=raw, ContentType="application/pdf"
    )
    return digest


def load_pdf(digest):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid PDF digest")
    obj = storage().get_object(Bucket=bucket(), Key=f"pdf/{digest}.pdf")
    with obj["Body"] as stream:
        raw = stream.read(MAX_PDF + 1)
    if len(raw) > MAX_PDF or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("PDF failed integrity check")
    return raw


EXTRACTION_VERSION = 1


def store_passages(db, pid, digest, collection, passages, *, page=None):
    rows = [
        (
            pid,
            number,
            chunk,
            uuid5(NAMESPACE_URL, f"{pid}/{digest}/{number}/{chunk}"),
            text,
            extractor,
        )
        for number, chunk, text, extractor in passages
    ]
    target = collection + "_pdfs"
    if rows:
        projection = retrieval.projection(db, collection)
        with vectors.client() as api:
            base = f"/collections/{target}"
            if api.get(base).status_code == 404:
                created = api.put(
                    base,
                    json={"vectors": {"size": projection.basis.shape[1], "distance": "Cosine"}},
                )
                if created.status_code != 409:
                    created.raise_for_status()
            for start in range(0, len(rows), 48):
                points = [
                    {"id": str(uid), "vector": vector}
                    for *_, uid, text, _extractor in rows[start : start + 48]
                    if (vector := projection.vector(text))
                ]
                if points:
                    api.put(
                        base + "/points", params={"wait": "true"}, json={"points": points}
                    ).raise_for_status()
    if page is None:
        db.execute("DELETE FROM kb.pdf_passage WHERE pid=%s", (pid,))
    else:
        db.execute("DELETE FROM kb.pdf_passage WHERE pid=%s AND page=%s", (pid, page))
    with db.cursor() as cur:
        cur.executemany(
            "INSERT INTO kb.pdf_passage(pid,page,chunk,point,passage,extractor) VALUES (%s,%s,%s,%s,%s,%s)",
            rows,
        )


def ocr_passages(page, text):
    return [(page, i // 1200, text[i : i + 1200], "docling-ocr") for i in range(0, len(text), 1200)]


def index(db, pid, digest, collection):
    raw = load_pdf(digest)
    out = subprocess.run(
        [sys.executable, "-m", "workshop_ml.pdf_text"],
        input=raw,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=40,
        check=True,
    )
    native = json.loads(out.stdout)
    (revision,) = db.execute(
        "SELECT revision FROM kb.literature_watch WHERE pid=%s", (pid,)
    ).fetchone()
    tables = evidence.table_pages(pid, revision, digest)
    scans = set(native["scans"])
    planned = sorted(scans | tables.keys())
    db.execute(
        "DELETE FROM kb.pdf_enrichment WHERE pid=%s AND NOT (page=ANY(%s::integer[]))",
        (pid, planned),
    )
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO kb.pdf_enrichment AS e(pid,page,sha256,plan) VALUES (%s,%s,%s,%s)
            ON CONFLICT(pid,page) DO UPDATE SET sha256=excluded.sha256,plan=excluded.plan,
            completed=false,ocr_text='',extractor=NULL,next_attempt=now(),last_error=NULL
            WHERE (e.sha256,e.plan) IS DISTINCT FROM (excluded.sha256,excluded.plan)""",
            (
                (pid, p, digest, Jsonb({"ocr": p in scans, "cells": tables.get(p, [])}))
                for p in planned
            ),
        )
    cached = dict(
        db.execute(
            "SELECT page,ocr_text FROM kb.pdf_enrichment WHERE pid=%s AND completed AND ocr_text<>''",
            (pid,),
        )
    )
    rows = [(p, c, t, "pdfium") for p, c, t in native["passages"] if p not in cached]
    for p, text in cached.items():
        rows.extend(ocr_passages(p, text))
    store_passages(db, pid, digest, collection, rows)
    db.execute(
        "UPDATE kb.literature_watch SET status=%s,collection=%s,extraction_version=%s,indexed_at=now(),last_error=NULL WHERE pid=%s",
        ("indexed" if rows else "no_text", collection, EXTRACTION_VERSION, pid),
    )
    record_version(db, pid)


def record_version(db, pid):
    db.execute(
        """INSERT INTO kb.literature_pdf_version AS v(pid,revision,sha256,pdf_url,license,license_source,published)
           SELECT pid,revision,sha256,pdf_url,license,license_source,published FROM kb.current_pdf_version
           WHERE pid=%s ON CONFLICT (pid,revision,sha256) DO UPDATE SET published=true
           WHERE excluded.published AND NOT v.published""",
        (pid,),
    )


def dense_passages(db, collection, query):
    """Skip obsolete points from replaced PDF versions or withdrawn publications."""
    limit = 20
    valid = []
    offset = 0
    deadline = time.monotonic() + 8
    vector = retrieval.projection(db, collection).vector(query)
    with vectors.client() as api:
        while len(valid) < limit and (remaining := deadline - time.monotonic()) > 0:
            try:
                api.timeout = remaining_timeout(remaining)
                batch = vectors.nearest(api, collection + "_pdfs", vector, limit, offset=offset)
            except httpx.TimeoutException:
                break
            if not batch:
                break
            current = {
                row[0]
                for row in db.execute(
                    """SELECT p.point::text FROM kb.pdf_passage p JOIN kb.indexed_literature USING(pid)
                       WHERE p.point=ANY(%s::uuid[])""",
                    (batch,),
                )
            }
            valid.extend(uid for uid in batch if uid in current)
            if len(batch) < limit:
                break
            offset += len(batch)
    return valid[:limit]


def version_label(pid, revision, source, pdf_url, digest):
    match = re.fullmatch(re.escape(PMC) + r"/metadata/(PMC[1-9]\d*\.[1-9]\d*)\.json", source or "")
    if match and pdf_url == f"{PMC}/{match[1]}/{match[1]}.pdf":
        return match[1]
    if (
        ARXIV.fullmatch(pid)
        and VERSION.fullmatch(revision or "")
        and source == f"https://arxiv.org/abs/{pid}{revision}"
    ):
        return revision
    return f"sha256:{digest}" if digest else ""


def reading_text(passage):
    # PDFium can insert STX at a discretionary line break inside a word.
    # Normalize at read time so editions already indexed use the same convention.
    return re.sub(r"(?<=[^\W\d_])\x02(?=[^\W\d_])", "", passage)


def starts_in_references(preceding_chunks):
    # A title may itself be a complete sentence. Keep the section context even
    # when retrieval starts in the middle of a reference list on a later page.
    for body in preceding_chunks:  # nearest chunk first
        boundaries = list(section_changes(body))
        if boundaries:
            return boundaries[-1][1]
    return False


def search(db, query):
    if not query or not db.execute("SELECT 1 FROM kb.pdf_passage LIMIT 1").fetchone():
        return []
    lexical = [
        r[0]
        for r in db.execute(
            """SELECT p.point::text FROM kb.pdf_passage p JOIN kb.indexed_literature w USING(pid),
        websearch_to_tsquery('english',%s) q WHERE p.terms @@ q OR to_tsvector('english',w.title) @@ q
        ORDER BY ts_rank_cd(p.terms,q) DESC,p.pid,p.page,p.chunk LIMIT 20""",
            (query,),
        )
    ]
    (collection,) = db.execute("SELECT collection FROM kb.catalog").fetchone()
    dense = []
    try:
        dense = dense_passages(db, collection, query)
    except httpx.HTTPError:
        pass
    ranks = Counter()
    for hits in (lexical, dense):
        for i, uid in enumerate(hits):
            ranks[uid] += 1 / (61 + i)
    ranked = sorted(ranks, key=lambda uid: (-ranks[uid], uid))[:5]
    rows = db.execute(
        """SELECT w.pid,w.title,w.sha256,w.license,w.license_source,w.pdf_url,v.revision,p.page,p.passage,p.extractor,e.extractor,
        ARRAY(SELECT s.passage FROM kb.pdf_passage s WHERE s.pid=p.pid
              AND (s.page,s.chunk)<(p.page,p.chunk) AND s.passage ~* %s
              ORDER BY s.page DESC,s.chunk DESC),p.point::text
        FROM kb.pdf_passage p JOIN kb.indexed_literature w USING(pid)
        LEFT JOIN kb.current_pdf_version v ON (v.pid,v.sha256)=(w.pid,w.sha256)
        LEFT JOIN kb.pdf_enrichment e ON (e.pid,e.page,e.sha256)=(p.pid,p.page,w.sha256) AND p.extractor='docling-ocr'
        WHERE p.point=ANY(%s::uuid[])""",
        (SECTION_KEYWORDS, ranked),
    )
    return [
        {
            "id": pid,
            "title": title,
            "sha256": sha,
            "license": license_code,
            "license_source": source,
            "url": publication_url(pid),
            "pdf_url": f"{url}#page={page}",
            "page": page,
            "version": version_label(pid, revision, source, url, sha),
            "extractor": extractor,
            "extractor_version": release,
            "in_references": starts_in_references(prior),
            "passage": reading_text(text[:1200]) if extractor == "pdfium" else text[:1200],
        }
        for pid, title, sha, license_code, source, url, revision, page, text, extractor, release, prior, _ in sorted(
            rows, key=lambda row: ranked.index(row[-1])
        )
    ]


def published_pdf(digest):
    with terminology.connect() as db:
        if not db.execute(
            "SELECT 1 FROM kb.literature_pdf_version WHERE sha256=%s AND published LIMIT 1",
            (digest,),
        ).fetchone():
            return None
    return load_pdf(digest)
