"""Discover recent publications, acquire their PDFs and index them in the shared research library."""

import argparse
import logging
import os
import re
import time

import httpx

from . import agents, article_sources, evidence, guardrails, literature, pdf_library, terminology

LOG = logging.getLogger(__name__)


def discover(topics):
    found = 0
    for topic in topics:
        approved = guardrails.public_topic(topic)
        if not approved:
            raise ValueError("Watch topics must use public scientific terms")
        for provider in (agents.ArxivAgent(), agents.PubMedAgent()):
            query = provider.precise(approved.split())
            try:
                results = literature.citations(
                    provider.source, query, int(time.time() // 3600), recent=True
                )
            except Exception as error:
                LOG.warning(
                    "Literature watch %s unavailable (%s)", provider.source, type(error).__name__
                )
                continue
            with terminology.connect() as db:
                for paper in results:
                    pid = paper["id"]
                    revision = paper.get("revision") or paper.get("published", "")
                    valid = (
                        provider.source == "arxiv"
                        and article_sources.ARXIV.fullmatch(pid)
                        and re.fullmatch(r"v[1-9]\d*", revision)
                    ) or (provider.source == "pubmed" and re.fullmatch(r"pmid:[1-9]\d{0,8}", pid))
                    if not valid or not guardrails.safe_title(paper["title"]):
                        continue
                    doi = paper.get("doi") or ""
                    db.execute(
                        """INSERT INTO kb.literature_watch(pid,title,revision,doi) VALUES (%s,%s,%s,%s)
                        ON CONFLICT(pid) DO UPDATE SET seen_at=now(),title=excluded.title,
                        status=CASE WHEN kb.literature_watch.revision<>excluded.revision THEN 'queued' ELSE kb.literature_watch.status END,
                        next_attempt=CASE WHEN kb.literature_watch.revision<>excluded.revision THEN now() ELSE kb.literature_watch.next_attempt END,
                        revision=excluded.revision""",
                        (
                            pid,
                            paper["title"],
                            revision,
                            doi if article_sources.DOI.fullmatch(doi) else "",
                        ),
                    )
                    found += 1
    return found


def fetch_one(db, client):
    row = db.execute("""SELECT pid,revision,doi FROM kb.literature_watch WHERE status IN ('queued','unavailable')
                      AND next_attempt<=now() ORDER BY next_attempt,pid LIMIT 1 FOR UPDATE SKIP LOCKED""").fetchone()
    if not row:
        return False
    pid, revision, doi = row
    try:
        result = article_sources.acquire(client, pid, revision, doi)
        if result is None:
            db.execute(
                """UPDATE kb.literature_watch SET status='unavailable',last_error='no_reusable_pdf',
                          next_attempt=now()+ interval '7 days' WHERE pid=%s""",
                (pid,),
            )
        else:
            raw, url, license_code, source, doi = result
            digest = pdf_library.store_pdf(raw)
            db.execute(
                """UPDATE kb.literature_watch SET status='stored',sha256=%s,pdf_url=%s,license=%s,
                license_source=%s,doi=%s,next_attempt=now(),last_error=NULL WHERE pid=%s""",
                (digest, url, license_code, source, doi, pid),
            )
    except Exception as error:
        retry(db, pid, error)
    return True


def retry(db, pid, error):
    LOG.warning("Literature pipeline %s retry (%s)", pid, type(error).__name__)
    db.execute(
        "UPDATE kb.literature_watch SET last_error=%s,next_attempt=now()+interval '1 hour' WHERE pid=%s",
        (type(error).__name__, pid),
    )


def index_one(db):
    row = db.execute(
        """SELECT w.pid,w.sha256,c.collection FROM kb.literature_watch w CROSS JOIN kb.catalog c
             WHERE w.next_attempt<=now() AND (w.status='stored' OR (w.status IN ('indexed','no_text')
             AND (w.collection IS DISTINCT FROM c.collection OR w.extraction_version<%s)))
             ORDER BY w.next_attempt,w.pid LIMIT 1 FOR UPDATE OF w SKIP LOCKED""",
        (pdf_library.EXTRACTION_VERSION,),
    ).fetchone()
    if not row:
        return False
    try:
        with db.transaction():
            pdf_library.index(db, *row)
    except Exception as error:
        retry(db, row[0], error)
    return True


def cycle(topics, limit):
    if os.getenv("LITERATURE_LIVE", "1") != "1":
        return
    with terminology.connect() as db:
        terminology.begin_update(db)
        with db.cursor() as cur:
            cur.executemany(
                """INSERT INTO kb.literature_watch(pid,revision,title) SELECT pid,%s,title FROM kb.paper WHERE pid=%s
                ON CONFLICT(pid) DO NOTHING""",
                sorted(
                    {
                        (card["version"], card["publication_id"])
                        for card in evidence.approved_cards().values()
                    }
                ),
            )
    discover(topics)
    with httpx.Client(
        timeout=httpx.Timeout(12, connect=5), trust_env=False, follow_redirects=False
    ) as client:
        for process in (lambda db: fetch_one(db, client), index_one):
            for _ in range(limit):
                with terminology.connect() as db:
                    if not process(db):
                        break


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--watch", action="store_true", help="Repeat the cycle at the configured interval"
    )
    parser.add_argument("--topic", action="append", help="Public scientific keywords, repeatable")
    parser.add_argument("--limit", type=int, default=24)
    args = parser.parse_args(argv)
    topics = args.topic or [
        t.strip()
        for t in os.getenv(
            "LITERATURE_WATCH_TOPICS",
            "polyp segmentation,medical image classification,cell counting",
        ).split(",")
    ]
    interval = int(os.getenv("LITERATURE_WATCH_INTERVAL", "86400"))
    if (
        not 1 <= args.limit <= 256
        or not 1 <= len(topics) <= 16
        or interval < 60
        or not all(guardrails.public_topic(t) for t in topics)
    ):
        parser.error("Invalid public watch configuration")
    while True:
        try:
            cycle(topics, args.limit)
        except Exception as error:
            if not args.watch:
                raise
            LOG.warning("Literature cycle unavailable (%s)", type(error).__name__)
        if not args.watch:
            break
        time.sleep(interval)


if __name__ == "__main__":
    main()
