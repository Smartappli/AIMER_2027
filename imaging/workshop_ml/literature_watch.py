"""Discover recent publications, acquire their PDFs and index them in the shared research library."""

import argparse
import logging
import os
import time
from urllib.parse import quote

import httpx
from psycopg.types.json import Jsonb

from langchain_scientific_literature.base import normalize_doi
from langchain_scientific_literature.crossref import CrossrefUpdatesRetriever

from . import agents, article_sources, evidence, guardrails, literature, pdf_library, terminology

LOG = logging.getLogger(__name__)


def seed_catalog(db, sources):
    """Enrol public catalogue identifiers once, keeping the state of known downloads."""
    reviewed = {
        card["publication_id"]: card["version"] for card in evidence.approved_cards().values()
    }
    rows = db.execute(
        """SELECT p.pid,p.title,p.metadata->>'version',p.metadata->>'doi'
           FROM kb.paper p WHERE NOT EXISTS (SELECT 1 FROM kb.literature_watch w WHERE w.pid=p.pid)
           ORDER BY p.pid"""
    )
    pending = []
    for pid, title, version, reported_doi in rows:
        if not guardrails.safe_title(title):
            continue
        doi = normalize_doi(reported_doi)
        revision = ""
        if article_sources.ARXIV.fullmatch(pid):
            if "arxiv" not in sources:
                continue
            version = version or reviewed.get(pid) or ""
            if article_sources.VERSION.fullmatch(version):
                revision = version
        elif pid.startswith("https://doi.org/") and (doi := normalize_doi(pid)):
            pid = "https://doi.org/" + quote(doi, safe="/")
        elif not article_sources.PMID.fullmatch(pid) or not {"pubmed", "europepmc"}.intersection(
            sources
        ):
            continue
        pending.append((pid, title, revision, doi))
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO kb.literature_watch(pid,title,revision,doi) VALUES (%s,%s,%s,%s)
               ON CONFLICT(pid) DO NOTHING""",
            pending,
        )


def queue_revision(db, pid, revision):
    db.execute(
        """UPDATE kb.literature_watch SET revision=%s,status='queued',next_attempt=now(),
           sha256=NULL,pdf_url=NULL,license=NULL,license_source=NULL,collection=NULL,
           indexed_at=NULL,extraction_version=0,last_error=NULL WHERE pid=%s""",
        (revision, pid),
    )


def remember(db, source, paper):
    pid = paper["id"]
    doi = normalize_doi(paper.get("doi"))
    revision = ""
    if source == "arxiv":
        revision = paper.get("revision") or ""
        if not article_sources.ARXIV.fullmatch(pid) or not article_sources.VERSION.fullmatch(
            revision
        ):
            return False
    elif article_sources.PMID.fullmatch(pid):
        if source == "pubmed":
            revision = paper.get("published") or ""
    elif not (pid.startswith("https://doi.org/") and doi and normalize_doi(pid) == doi):
        return False

    if not guardrails.safe_title(paper["title"]):
        return False
    if source == "openalex" and paper.get("editorial_status") == "retracted":
        db.execute(
            """INSERT INTO kb.openalex_retraction AS r(pid,doi) VALUES (%s,%s)
               ON CONFLICT(pid) DO UPDATE SET doi=coalesce(nullif(excluded.doi,''),r.doi)""",
            (pid, doi),
        )
        return False

    # Among arXiv revisions, v10 follows v9. A stale discovery response must
    # never roll back a version already confirmed by an exact identifier lookup.
    row = db.execute(
        """INSERT INTO kb.literature_watch AS w(pid,title,revision,doi) VALUES (%s,%s,%s,%s)
           ON CONFLICT(pid) DO UPDATE SET seen_at=now(),title=excluded.title,
             doi=coalesce(nullif(excluded.doi,''),w.doi)
           WHERE excluded.revision NOT LIKE 'v%%'
              OR w.revision !~ '^v[1-9][0-9]*$'
              OR (length(excluded.revision),excluded.revision COLLATE "C") >= (length(w.revision),w.revision COLLATE "C")
           RETURNING revision""",
        (pid, paper["title"], revision, doi),
    ).fetchone()
    if row and revision and revision != row[0]:
        queue_revision(db, pid, revision)
    return row is not None


def discover(topics):
    found = 0
    providers = agents.discovery_providers()
    for topic in topics:
        approved = guardrails.public_topic(topic)
        if not approved:
            raise ValueError("Watch topics must use public scientific terms")
        for provider in providers:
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
                found += sum(remember(db, provider.source, paper) for paper in results)
    return found


def check_doi(db):
    row = db.execute(
        """SELECT d.doi FROM kb.literature_doi_check d WHERE d.next_check<=now()
           AND EXISTS (SELECT 1 FROM kb.literature_watch w WHERE lower(w.doi)=d.doi)
           ORDER BY d.next_check,d.doi LIMIT 1 FOR UPDATE OF d SKIP LOCKED"""
    ).fetchone()
    if not row:
        return False
    (doi,) = row
    try:
        if normalize_doi(doi) != doi:
            raise ValueError("Invalid public DOI")
        notices = CrossrefUpdatesRetriever(top_k=50).invoke(doi)
    except Exception as exc:
        LOG.warning("Crossref update lookup unavailable (%s)", type(exc).__name__)
        db.execute(
            """UPDATE kb.literature_doi_check SET next_check=now()+interval '1 day',last_error=%s
               WHERE doi=%s""",
            (type(exc).__name__, doi),
        )
        return True
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO kb.literature_notice(doi,notice_doi,update_type,metadata) VALUES (%s,%s,%s,%s)
               ON CONFLICT (doi,notice_doi,update_type) DO UPDATE SET metadata=excluded.metadata""",
            [
                (doi, meta["doi"], meta["update_type"], Jsonb(meta))
                for notice in notices
                if (meta := notice.metadata)["original_doi"] == doi
            ],
        )
    db.execute(
        "UPDATE kb.literature_doi_check SET next_check=now()+interval '7 days',last_error=NULL WHERE doi=%s",
        (doi,),
    )
    return True


def check_arxiv(db, client):
    row = db.execute(
        """SELECT pid,revision FROM kb.literature_watch WHERE arxiv_next_check<=now()
           AND pid ~ %s ORDER BY arxiv_next_check,pid LIMIT 1 FOR UPDATE SKIP LOCKED""",
        ("^" + article_sources.ARXIV.pattern + "$",),
    ).fetchone()
    if not row:
        return False
    pid, revision = row
    try:
        record = article_sources.arxiv_record(client, pid)
        latest = article_sources.arxiv_version(record)
    except Exception as exc:
        LOG.warning("arXiv revision lookup unavailable (%s)", type(exc).__name__)
        db.execute(
            "UPDATE kb.literature_watch SET arxiv_next_check=now()+interval '1 day' WHERE pid=%s",
            (pid,),
        )
        return True
    if latest and (
        not article_sources.VERSION.fullmatch(revision) or int(latest[1:]) > int(revision[1:])
    ):
        queue_revision(db, pid, latest)
    db.execute(
        """UPDATE kb.literature_watch SET arxiv_next_check=now()+interval '7 days',
           doi=coalesce(nullif(%s,''),doi) WHERE pid=%s""",
        (normalize_doi(record.get("doi")), pid),
    )
    return True


def fetch_one(db, client):
    row = db.execute(
        """SELECT w.pid,w.revision,w.doi,w.title FROM kb.literature_watch w
           WHERE status IN ('queued','unavailable') AND next_attempt<=now()
           AND (w.revision<>'' OR w.pid !~ %s)
           AND NOT EXISTS (SELECT 1 FROM kb.retracted_literature r WHERE r.pid=w.pid)
           ORDER BY next_attempt,(pid LIKE 'pmid:%%') DESC,pid LIMIT 1 FOR UPDATE OF w SKIP LOCKED""",
        ("^" + article_sources.ARXIV.pattern + "$",),
    ).fetchone()
    if not row:
        return False
    pid, revision, doi, title = row
    try:
        result = article_sources.acquire(client, pid, revision, doi)
        if result is None:
            if article_sources.ARXIV.fullmatch(pid) and (journal_doi := normalize_doi(doi)):
                remember(
                    db,
                    "doi",
                    {
                        "id": "https://doi.org/" + quote(journal_doi, safe="/"),
                        "title": title,
                        "doi": journal_doi,
                    },
                )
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
            pdf_library.record_version(db, pid)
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
             WHERE NOT EXISTS (SELECT 1 FROM kb.retracted_literature r WHERE r.pid=w.pid)
             AND w.next_attempt<=now() AND (w.status='stored' OR (w.status IN ('indexed','no_text')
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
    sources = literature.enabled_sources()
    with terminology.connect() as db:
        terminology.begin_update(db)
        seed_catalog(db, sources)
    if topics:
        discover(topics)
    with httpx.Client(
        timeout=httpx.Timeout(12, connect=5), trust_env=False, follow_redirects=False
    ) as client:
        processes = []
        if "arxiv" in sources:
            processes.append((lambda db: check_arxiv(db, client), min(limit, 8)))
        if "crossref" in sources:
            with terminology.connect() as db:
                db.execute(
                    """INSERT INTO kb.literature_doi_check(doi)
                       SELECT DISTINCT lower(doi) FROM kb.literature_watch WHERE doi<>''
                       ON CONFLICT DO NOTHING"""
                )
            processes.append((check_doi, min(limit, 8)))
        processes.extend([(lambda db: fetch_one(db, client), limit), (index_one, limit)])
        for process, budget in processes:
            for _ in range(budget):
                with terminology.connect() as db:
                    if not process(db):
                        break


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--watch", action="store_true", help="Repeat the cycle at the configured interval"
    )
    discovery = parser.add_mutually_exclusive_group()
    discovery.add_argument(
        "--topic", action="append", help="Public scientific keywords, repeatable"
    )
    discovery.add_argument(
        "--catalog-only",
        action="store_true",
        help="Process tracked and catalogue PDFs without searching for new publications by topic",
    )
    parser.add_argument("--limit", type=int, default=24)
    args = parser.parse_args(argv)
    topics = (
        []
        if args.catalog_only
        else args.topic
        or [
            t.strip()
            for t in os.getenv(
                "LITERATURE_WATCH_TOPICS",
                "polyp segmentation,medical image classification,cell counting",
            ).split(",")
        ]
    )
    interval = int(os.getenv("LITERATURE_WATCH_INTERVAL", "86400"))
    if (
        not 1 <= args.limit <= 256
        or (not args.catalog_only and not 1 <= len(topics) <= 16)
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
