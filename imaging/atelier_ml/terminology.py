"""Import the OMOP CDM 5.4 vocabulary subset from an authorized Athena export."""

import argparse
import hashlib
import re
import time
import zipfile
from contextlib import ExitStack
from pathlib import Path

import psycopg
from psycopg import sql

TABLES = {
    "vocabulary": "vocabulary_id vocabulary_name vocabulary_reference vocabulary_version vocabulary_concept_id",
    "concept": "concept_id concept_name domain_id vocabulary_id concept_class_id standard_concept concept_code valid_start_date valid_end_date invalid_reason",
    "concept_synonym": "concept_id concept_synonym_name language_concept_id",
    "concept_relationship": "concept_id_1 concept_id_2 relationship_id valid_start_date valid_end_date invalid_reason",
    "concept_ancestor": "ancestor_concept_id descendant_concept_id min_levels_of_separation max_levels_of_separation",
}


def connect():
    import os

    return psycopg.connect(
        os.environ.get("KNOWLEDGE_DATABASE_URL", ""),
        dbname=os.environ.get("PGDATABASE") or None,
        connect_timeout=5,
    )


def begin_update(db):
    db.execute("SELECT pg_advisory_xact_lock(16755933)")
    db.execute(Path(__file__).with_name("knowledge.sql").read_text(encoding="utf-8"))


def phrases(text):
    words = re.findall(r"[^\W_]+", text.lower())
    return {
        " ".join(words[start : start + size])
        for size in range(1, 7)
        for start in range(len(words) - size + 1)
        if size > 1 or len(words[start]) >= 3
    }


def annotate(db):
    db.execute("DELETE FROM kb.mention")
    if not db.execute("SELECT 1 FROM kb.term LIMIT 1").fetchone():
        return
    db.execute("CREATE TEMP TABLE mention_terms(pid text, term text) ON COMMIT DROP")
    papers = db.execute("SELECT pid,title,metadata->>'abstract' FROM kb.paper").fetchall()
    with db.cursor().copy("COPY mention_terms FROM STDIN") as stream:
        for pid, title, abstract in papers:
            for term in phrases(title) | phrases(abstract or ""):
                stream.write_row((pid, term))
    db.execute("ANALYZE mention_terms")
    db.execute("""
        INSERT INTO kb.mention SELECT DISTINCT matched.concept_id,matched.pid FROM (
            SELECT min(t.concept_id) AS concept_id,p.pid
            FROM mention_terms p JOIN kb.term t USING(term)
            JOIN omop.concept c USING(concept_id)
            WHERE c.vocabulary_id='SNOMED' AND c.standard_concept IN ('S','C')
            GROUP BY p.pid,p.term HAVING count(DISTINCT t.concept_id)=1
        ) matched
    """)


def _members(path, stack):
    if path.is_dir():
        names = [p for p in path.rglob("*") if p.is_file()]

        def opener(p):
            return p.open("rb")
    else:
        archive = stack.enter_context(zipfile.ZipFile(path))
        names = archive.namelist()
        opener = archive.open
    result = {}
    for table in TABLES:
        files = [p for p in names if Path(p).name.casefold() == table + ".csv"]
        if len(files) != 1:
            raise ValueError(f"Expected exactly one {table.upper()}.csv")
        result[table] = (opener, files[0])
    return result


def import_athena(path):
    digest = hashlib.sha256()
    with ExitStack() as stack, connect() as db:
        members = _members(Path(path), stack)
        begin_update(db)
        for table, header in TABLES.items():
            name = sql.Identifier("omop", table)
            db.execute(sql.SQL("DELETE FROM {}").format(name))
            opener, member = members[table]
            with opener(member) as source:
                fields = source.readline(4096).decode("utf-8-sig").strip().lower().split("\t")
                if len(fields) != len(set(fields)) or set(fields) != set(header.split()):
                    raise ValueError(f"Unexpected Athena header in {table}")
                digest.update((table + "\t" + "\t".join(fields) + "\n").encode())
                command = sql.SQL(
                    "COPY {} ({}) FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', QUOTE E'\\b', ENCODING 'UTF8')"
                ).format(name, sql.SQL(",").join(map(sql.Identifier, fields)))
                with db.cursor().copy(command) as target:
                    while block := source.read(1024 * 1024):
                        digest.update(block)
                        target.write(block)
        version = db.execute(
            "SELECT vocabulary_version FROM omop.vocabulary WHERE vocabulary_id='SNOMED'"
        ).fetchone()
        if (
            not version
            or not version[0]
            or not db.execute(
                "SELECT 1 FROM omop.concept WHERE vocabulary_id='SNOMED' AND invalid_reason IS NULL "
                "AND CURRENT_DATE BETWEEN valid_start_date AND valid_end_date LIMIT 1"
            ).fetchone()
        ):
            raise ValueError("An active, versioned SNOMED vocabulary is required")
        db.execute("DELETE FROM kb.term")
        db.execute("""
            INSERT INTO kb.term
            WITH active AS (
                SELECT c.concept_id,c.concept_name,c.concept_code FROM omop.concept c
                WHERE c.invalid_reason IS NULL AND CURRENT_DATE BETWEEN c.valid_start_date AND c.valid_end_date
                  AND (c.vocabulary_id='SNOMED' OR EXISTS (
                    SELECT 1 FROM omop.concept_relationship r
                    JOIN omop.concept dest ON dest.concept_id=r.concept_id_2
                    WHERE r.concept_id_1=c.concept_id AND r.relationship_id='Maps to'
                    AND r.invalid_reason IS NULL AND dest.vocabulary_id='SNOMED')))
            SELECT DISTINCT trim(regexp_replace(lower(n.label),'[^[:alnum:]]+', ' ', 'g')),n.id
            FROM (SELECT concept_name AS label,concept_id AS id FROM active
                  UNION ALL SELECT concept_code,concept_id FROM active
                  UNION ALL SELECT s.concept_synonym_name,s.concept_id FROM omop.concept_synonym s JOIN active USING(concept_id)) n
            WHERE length(n.label) >= 3
        """)
        annotate(db)
        db.execute(
            """INSERT INTO kb.vocabulary_release(singleton,version,fingerprint) VALUES(true,%s,%s)
          ON CONFLICT(singleton) DO UPDATE SET version=excluded.version,fingerprint=excluded.fingerprint,imported_at=now()""",
            (version[0], digest.hexdigest()),
        )
        return version[0]


def paths(db, query):
    rows = db.execute(
        """
        WITH seed AS (
            SELECT c.concept_id,c.concept_code,t.term, c.vocabulary_id FROM kb.term t
            JOIN omop.concept c USING(concept_id)
            WHERE t.term=ANY(%s) AND c.invalid_reason IS NULL AND CURRENT_DATE BETWEEN c.valid_start_date AND c.valid_end_date
            ORDER BY length(t.term) DESC,c.concept_id LIMIT 16
        ), hops AS (
            SELECT s.*,s.concept_id AS dest,'mention' AS edge,0 AS depth FROM seed s
            UNION ALL
            SELECT s.*,a.descendant_concept_id,'ancestor of',1 FROM seed s
            JOIN omop.concept_ancestor a ON s.concept_id=a.ancestor_concept_id AND a.min_levels_of_separation=1
            WHERE s.vocabulary_id='SNOMED'
            UNION ALL
            SELECT s.*,r.concept_id_2,'Maps to',1 FROM seed s
            JOIN omop.concept_relationship r ON r.concept_id_1=s.concept_id AND r.relationship_id='Maps to'
            WHERE r.invalid_reason IS NULL AND CURRENT_DATE BETWEEN r.valid_start_date AND r.valid_end_date
        )
        SELECT DISTINCT ON (m.pid) m.pid,h.concept_code,h.vocabulary_id,h.edge,d.concept_code,d.concept_name,v.version,h.depth,length(h.term)
        FROM hops h JOIN kb.mention m ON m.concept_id=h.dest JOIN omop.concept d ON d.concept_id=h.dest
        CROSS JOIN kb.vocabulary_release v
        WHERE d.vocabulary_id='SNOMED' AND d.invalid_reason IS NULL AND CURRENT_DATE BETWEEN d.valid_start_date AND d.valid_end_date
        ORDER BY m.pid,length(h.term) DESC,h.depth,h.concept_code,d.concept_code
    """,
        (sorted(phrases(query)),),
    ).fetchall()
    rows.sort(key=lambda r: (-r[8], r[7], r[0]))
    return {
        pid: {
            "source_code": src,
            "source_vocabulary": vocab,
            "relation": edge,
            "snomed_code": dest,
            "concept": name,
            "version": version,
            "publication": pid,
        }
        for pid, src, vocab, edge, dest, name, version, _, _ in rows[:32]
    }


def wait_for_zip(folder, interval=15):
    previous = None
    print(f"Waiting for one complete Athena ZIP in {folder}", flush=True)
    while True:
        files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".zip"]
        if len(files) > 1:
            raise ValueError(
                "Multiple archives in the inbox. Specify the intended ZIP by filename."
            )
        if files:
            archive = files[0]
            stat = archive.stat()
            signature = (archive, stat.st_size, stat.st_mtime_ns)
            if signature == previous and zipfile.is_zipfile(archive):
                return archive
            previous = signature
        time.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path, help="Local Athena ZIP or extracted folder")
    parser.add_argument(
        "--wait-for-zip", action="store_true", help="Wait for a complete ZIP in the given inbox"
    )
    args = parser.parse_args()
    source = wait_for_zip(args.dump) if args.wait_for_zip else args.dump
    print(f"Importing {source.name}", flush=True)
    print(f"Active SNOMED vocabulary: {import_athena(source)}", flush=True)
