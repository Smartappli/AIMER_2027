"""Durable article PDFs, versioned passage vectors and a local hybrid reading list."""

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from uuid import NAMESPACE_URL, uuid5

import boto3
import httpx
from botocore.config import Config
from botocore.exceptions import ClientError

from . import retrieval, terminology, vectors
from .article_sources import MAX_PDF
from .catalog import publication_url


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
    pages = json.loads(out.stdout)
    rows = [
        (pid, page, chunk, uuid5(NAMESPACE_URL, f"{pid}/{digest}/{page}/{chunk}"), text)
        for page, chunk, text in pages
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
                    for *_, uid, text in rows[start : start + 48]
                    if (vector := projection.vector(text))
                ]
                if points:
                    api.put(
                        base + "/points", params={"wait": "true"}, json={"points": points}
                    ).raise_for_status()
    db.execute("DELETE FROM kb.pdf_passage WHERE pid=%s", (pid,))
    with db.cursor() as cur:
        cur.executemany(
            "INSERT INTO kb.pdf_passage(pid,page,chunk,point,passage) VALUES (%s,%s,%s,%s,%s)", rows
        )
    db.execute(
        "UPDATE kb.literature_watch SET status=%s,collection=%s,indexed_at=now(),last_error=NULL WHERE pid=%s",
        ("indexed" if rows else "no_text", collection, pid),
    )


def search(db, query):
    if not query or not db.execute("SELECT 1 FROM kb.pdf_passage LIMIT 1").fetchone():
        return []
    lexical = [
        r[0]
        for r in db.execute(
            """SELECT p.point::text FROM kb.pdf_passage p JOIN kb.literature_watch w USING(pid),
        websearch_to_tsquery('english',%s) q WHERE w.status='indexed' AND (p.terms @@ q OR to_tsvector('english',w.title) @@ q)
        ORDER BY ts_rank_cd(p.terms,q) DESC,p.pid,p.page,p.chunk LIMIT 20""",
            (query,),
        )
    ]
    (collection,) = db.execute("SELECT collection FROM kb.catalog").fetchone()
    dense = []
    try:
        with vectors.client() as api:
            dense = vectors.nearest(
                api, collection + "_pdfs", retrieval.projection(db, collection).vector(query), 20
            )
    except httpx.HTTPError:
        pass
    ranks = Counter()
    for hits in (lexical, dense):
        for i, uid in enumerate(hits):
            ranks[uid] += 1 / (61 + i)
    rows = db.execute(
        """SELECT w.pid,w.title,w.sha256,w.license,w.license_source,w.pdf_url,p.page,p.passage,p.point::text
        FROM kb.pdf_passage p JOIN kb.literature_watch w USING(pid)
        WHERE w.status='indexed' AND p.point=ANY(%s::uuid[])""",
        (list(ranks),),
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
            "passage": text[:420],
        }
        for pid, title, sha, license_code, source, url, page, text, _ in sorted(
            rows, key=lambda row: -ranks[row[-1]]
        )[:5]
    ]


def published_pdf(digest):
    with terminology.connect() as db:
        if not db.execute(
            "SELECT 1 FROM kb.literature_watch WHERE sha256=%s AND status IN ('indexed','no_text')",
            (digest,),
        ).fetchone():
            return None
    return load_pdf(digest)
