"""Publish and query a versioned, evidence-centred Neo4j projection of OMOP."""

import argparse
import logging
import os
import time
from uuid import uuid4

import httpx
import psycopg

from . import terminology
from .request_budget import remaining_timeout

FORMAT = 1
LOGGER = logging.getLogger(__name__)
# Source, edge and destination are fixed schema identifiers. Rows contain only keys
# and relationship validity dates. Descriptions and publication metadata stay in PostgreSQL.
EDGES = (
    ("AimerModel", "CITES", "AimerPaper", "SELECT model_id,pid FROM kb.citation"),
    ("AimerPaper", "MENTIONS", "AimerConcept", "SELECT pid,concept_id FROM kb.mention"),
    (
        "AimerConcept",
        "HAS_CHILD",
        "AimerConcept",
        """
        SELECT DISTINCT a.ancestor_concept_id,a.descendant_concept_id
        FROM (SELECT DISTINCT concept_id FROM kb.mention) m JOIN omop.concept_ancestor a
          ON a.descendant_concept_id=m.concept_id AND a.min_levels_of_separation=1
        JOIN omop.concept c ON c.concept_id=a.ancestor_concept_id
        WHERE c.vocabulary_id='SNOMED' AND c.invalid_reason IS NULL
          AND CURRENT_DATE BETWEEN c.valid_start_date AND c.valid_end_date
    """,
    ),
    (
        "AimerConcept",
        "MAPS_TO",
        "AimerConcept",
        """
        SELECT DISTINCT ON (r.concept_id_1,r.concept_id_2)
               r.concept_id_1,r.concept_id_2,r.valid_start_date::text,r.valid_end_date::text
        FROM (SELECT DISTINCT concept_id FROM kb.mention) m JOIN omop.concept_relationship r
          ON r.concept_id_2=m.concept_id AND r.relationship_id='Maps to'
        JOIN omop.concept c ON c.concept_id=r.concept_id_1
        WHERE r.concept_id_1<>r.concept_id_2 AND r.invalid_reason IS NULL
          AND CURRENT_DATE BETWEEN r.valid_start_date AND r.valid_end_date
          AND c.invalid_reason IS NULL AND CURRENT_DATE BETWEEN c.valid_start_date AND c.valid_end_date
        ORDER BY r.concept_id_1,r.concept_id_2,r.valid_end_date DESC
    """,
    ),
)
STATE = """
    SELECT k.fingerprint,v.fingerprint,v.version,g.edition,g.corpus,g.vocabulary,g.format
    FROM kb.catalog k CROSS JOIN kb.vocabulary_release v LEFT JOIN kb.graph_release g ON g.singleton
"""


class GraphError(RuntimeError):
    pass


def client(*, writer=False):
    return httpx.Client(
        base_url=os.environ["NEO4J_URL"].rstrip("/"),
        auth=(os.environ.get("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"]),
        trust_env=False,
        timeout=60 if writer else remaining_timeout(6),
    )


def cypher(api, statement, **parameters):
    response = api.post(
        "/db/neo4j/query/v2", json={"statement": statement, "parameters": parameters}
    )
    response.raise_for_status()
    data = response.json()
    if data.get("errors"):
        raise GraphError(data["errors"][0].get("code", "Neo4j query failed"))
    return data["data"]["values"]


def current(state):
    return state and state[3] and (state[0], state[1], FORMAT) == (state[4], state[5], state[6])


def copy_edges(db, api, edition, source, relation, dest, sql):
    statement = f"""
        UNWIND $rows AS row
        MERGE (a:{source} {{key:$edition+'|'+toString(row[0])}}) ON CREATE SET a.id=row[0],a.edition=$edition
        MERGE (b:{dest} {{key:$edition+'|'+toString(row[1])}}) ON CREATE SET b.id=row[1],b.edition=$edition
        MERGE (a)-[r:{relation}]->(b)
    """
    if relation == "MAPS_TO":
        statement += " SET r.activeFrom=date(row[2]),r.activeUntil=date(row[3])"
    statement += " RETURN count(*)"
    count = 0
    with db.cursor(name="graph_projection") as rows:
        rows.execute(sql)
        while batch := rows.fetchmany(750):
            if cypher(api, statement, rows=batch, edition=edition) != [[len(batch)]]:
                raise GraphError("Incomplete graph batch")
            count += len(batch)
    return count


def synchronize():
    with terminology.connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(16755933)")
        state = db.execute(STATE).fetchone()
        if not state:
            return None
        with client(writer=True) as api:
            if current(state) and cypher(
                api, "MATCH (v:AimerEdition {key:$id}) RETURN v.key", id=state[3]
            ):
                return state[3]
            edition = uuid4().hex
            for label in ("AimerModel", "AimerPaper", "AimerConcept", "AimerEdition"):
                cypher(
                    api,
                    f"CREATE CONSTRAINT {label}_key IF NOT EXISTS FOR (n:{label}) REQUIRE n.key IS UNIQUE",
                )
            counts = {
                edge: copy_edges(db, api, edition, source, edge, dest, sql)
                for source, edge, dest, sql in EDGES
            }
            cypher(
                api,
                "CREATE (v:AimerEdition {key:$id,corpus:$corpus,vocabulary:$vocab}) SET v += $counts RETURN v.key",
                id=edition,
                corpus=state[0],
                vocab=state[1],
                counts=counts,
            )
        db.execute(
            """INSERT INTO kb.graph_release VALUES(true,%s,%s,%s,%s) ON CONFLICT(singleton)
           DO UPDATE SET edition=excluded.edition,corpus=excluded.corpus,vocabulary=excluded.vocabulary,format=excluded.format""",
            (edition, state[0], state[1], FORMAT),
        )
        LOGGER.info("Published Neo4j edition %s with %s", edition, counts)
        return edition


WALK = """
    MATCH (v:AimerEdition {key:$edition})
    CALL {
        WITH v
        UNWIND $seeds AS q
        MATCH (s:AimerConcept {key:v.key+'|'+toString(q[0])})
        CALL {
            WITH s RETURN s AS d,'mention' AS edge,0 AS depth
            UNION ALL
            WITH s MATCH (s)-[:HAS_CHILD]->(d) RETURN d,'ancestor of' AS edge,1 AS depth
            UNION ALL
            WITH s MATCH (s)-[r:MAPS_TO]->(d) WHERE r.activeFrom <= date() AND date() <= r.activeUntil
            RETURN d,'Maps to' AS edge,1 AS depth
        }
        MATCH (d)<-[:MENTIONS]-(p:AimerPaper)
        WHERE EXISTS { MATCH (:AimerModel)-[:CITES]->(p) }
        WITH DISTINCT p.id AS pid,s.id AS sid,d.id AS did,edge,depth,q[1] AS termLength
        ORDER BY termLength DESC,depth,sid,did
        WITH pid,head(collect([sid,did,edge,depth,termLength])) AS path
        ORDER BY path[4] DESC,path[3],pid LIMIT 32
        RETURN collect([pid,path[0],path[1],path[2]]) AS hits
    }
    RETURN hits
"""


def paths(db, query):
    state = db.execute(STATE).fetchone()
    if not state:
        return {}, "no_vocabulary"
    if not current(state):
        return {}, "pending"
    seeds = db.execute(
        """
        SELECT c.concept_id,max(length(t.term)) AS n FROM kb.term t JOIN omop.concept c USING(concept_id)
        WHERE t.term=ANY(%s) AND c.invalid_reason IS NULL AND CURRENT_DATE BETWEEN c.valid_start_date AND c.valid_end_date
        GROUP BY c.concept_id ORDER BY n DESC,c.concept_id LIMIT 16
    """,
        (sorted(terminology.phrases(query)),),
    ).fetchall()
    if not seeds:
        return {}, "no_match"
    try:
        with client() as api:
            rows = cypher(api, WALK, edition=state[3], seeds=seeds)
    except httpx.HTTPError, GraphError:
        return {}, "unavailable"
    if not rows:
        return {}, "pending"
    hits = rows[0][0]
    ids = sorted({cid for _, src, dest, _ in hits for cid in (src, dest)})
    concepts = {
        i: (code, vocab, name)
        for i, code, vocab, name in db.execute(
            """
        SELECT concept_id,concept_code,vocabulary_id,concept_name FROM omop.concept
        WHERE concept_id=ANY(%s) AND invalid_reason IS NULL AND CURRENT_DATE BETWEEN valid_start_date AND valid_end_date
    """,
            (ids,),
        )
    }
    found = {
        pid: {
            "source_code": concepts[src][0],
            "source_vocabulary": concepts[src][1],
            "relation": edge,
            "snomed_code": concepts[dest][0],
            "concept": concepts[dest][2],
            "version": state[2],
            "publication": pid,
        }
        for pid, src, dest, edge in hits
        if src in concepts and dest in concepts
    }
    return found, "ready"


def watch(interval=60):
    while True:
        try:
            synchronize()
        except (httpx.HTTPError, psycopg.Error, GraphError) as error:
            LOGGER.warning("Graph projection pending (%s)", type(error).__name__)
        time.sleep(interval)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Reconcile catalogue and vocabulary editions every minute",
    )
    if parser.parse_args().watch:
        watch()
    else:
        print(synchronize() or "Waiting for a catalog and vocabulary")
