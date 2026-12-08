"""Drain page-level OCR and metric verification work independently of native indexing."""

import argparse
import hashlib
import json
import logging
import subprocess
import sys
import time
from pathlib import Path

from psycopg.types.json import Jsonb

from . import evidence, pdf_library, terminology
from .article_sources import MAX_PDF

LOG = logging.getLogger(__name__)


def extract(raw, page, plan):
    child = subprocess.run(
        [sys.executable, "-m", "workshop_ml.docling_page", str(page), json.dumps(plan)],
        input=raw,
        stdout=subprocess.PIPE,
        timeout=180,
        check=True,
    )
    return json.loads(child.stdout)


def save_checks(db, digest, page, cells, result):
    rows = []
    for cell, receipt in zip(cells, result["metrics"], strict=True):
        coords = tuple(cell[k] for k in ("table", "row", "column"))
        if coords != tuple(receipt[k] for k in ("table", "row", "column")):
            raise ValueError("Docling returned a different metric location")
        rows.append(
            (
                digest,
                page,
                *coords,
                receipt["status"],
                Jsonb(cell),
                Jsonb(receipt["observed"]),
                result["extractor"],
            )
        )
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO kb.metric_extraction(sha256,page,table_number,row_number,column_number,status,definition,observed,extractor)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(sha256,page,table_number,row_number,column_number)
            DO UPDATE SET status=excluded.status,definition=excluded.definition,observed=excluded.observed,
            extractor=excluded.extractor,checked_at=now()""",
            rows,
        )


def process_one(db):
    job = db.execute("""SELECT j.pid,j.page,j.sha256,j.plan,w.collection FROM kb.pdf_enrichment j
        JOIN kb.literature_watch w ON (w.pid,w.sha256)=(j.pid,j.sha256) JOIN kb.catalog c ON c.collection=w.collection
        WHERE NOT j.completed AND j.next_attempt<=now() AND w.status IN ('indexed','no_text')
        ORDER BY j.next_attempt,j.pid,j.page LIMIT 1 FOR UPDATE OF w,j SKIP LOCKED""").fetchone()
    if not job:
        return False
    pid, page, digest, plan, collection = job
    try:
        with db.transaction():
            result = extract(pdf_library.load_pdf(digest), page, plan)
            save_checks(db, digest, page, plan["cells"], result)
            text = result["text"]
            if text:
                pdf_library.store_passages(
                    db, pid, digest, collection, pdf_library.ocr_passages(page, text), page=page
                )
                db.execute("UPDATE kb.literature_watch SET status='indexed' WHERE pid=%s", (pid,))
            db.execute(
                "UPDATE kb.pdf_enrichment SET completed=true,ocr_text=%s,extractor=%s,last_error=NULL WHERE pid=%s AND page=%s",
                (text, result["extractor"], pid, page),
            )
    except Exception as error:
        LOG.warning("PDF enrichment retry for %s page %s (%s)", pid, page, type(error).__name__)
        db.execute(
            """UPDATE kb.pdf_enrichment SET last_error=%s,next_attempt=now()+interval '1 hour'
                   WHERE pid=%s AND page=%s""",
            (type(error).__name__, pid, page),
        )
    return True


def verify_file(path):
    with path.open("rb") as source:
        raw = source.read(MAX_PDF + 1)
    if len(raw) > MAX_PDF:
        raise ValueError("PDF exceeds the extraction budget")
    digest = hashlib.sha256(raw).hexdigest()
    card = next((c for c in evidence.approved_cards().values() if c["pdf_sha256"] == digest), None)
    if not card:
        raise ValueError("The PDF does not match a reviewed edition")
    pages = evidence.table_pages(card["publication_id"], card["version"], digest)
    with terminology.connect() as db:
        for page, cells in pages.items():
            result = extract(raw, page, {"ocr": False, "cells": cells})
            save_checks(db, digest, page, cells, result)
            for hit in result["metrics"]:
                print(
                    card["publication_id"],
                    page,
                    hit["table"],
                    hit["row"],
                    hit["column"],
                    hit["status"],
                )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--watch", action="store_true", help="Wait for more pages after draining the queue"
    )
    mode.add_argument(
        "--evidence-pdf", type=Path, help="Verify a local copy of an exact reviewed paper"
    )
    args = parser.parse_args(argv)
    with terminology.connect() as db:
        terminology.begin_update(db)
    if args.evidence_pdf:
        verify_file(args.evidence_pdf)
        return
    while True:
        with terminology.connect() as db:
            worked = process_one(db)
        if not worked:
            if not args.watch:
                return
            time.sleep(15)


if __name__ == "__main__":
    main()
