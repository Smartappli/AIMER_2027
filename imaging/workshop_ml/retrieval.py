"""Rank scientific papers, then traverse their attributed citations to installed models."""

import hashlib
import json
from collections import Counter
from uuid import NAMESPACE_URL, uuid4, uuid5

import httpx
from psycopg.types.json import Jsonb

from . import evidence, terminology, vectors
from . import graph as knowledge_graph

DEFAULTS = {
    "segmentation": ["unet", "unetplusplus", "fpn"],
    "classification": ["resnet18", "efficientnet_b0", "convnext_tiny"],
    "count": ["YOLO"],
}


class CatalogUnavailable(RuntimeError):
    pass


def publish(papers, models, cards=None):
    cards = cards or {}
    payload = json.dumps(
        [papers, models, sorted(cards.items())], sort_keys=True, ensure_ascii=False
    ).encode()
    fingerprint = hashlib.sha256(b"local-lsa64-v1\0" + payload).hexdigest()
    with terminology.connect() as db, vectors.client() as api:
        terminology.begin_update(db)
        previous = db.execute("SELECT fingerprint,collection FROM kb.catalog").fetchone()
        if (
            previous
            and previous[0] == fingerprint
            and vectors.size(api, previous[1]) == len(papers)
        ):
            return previous[1]
        collection = "aimer_papers_" + uuid4().hex
        rows, records = [], []
        for pid, item in sorted(papers.items()):
            uid = uuid5(NAMESPACE_URL, item["url"])
            title = item["title"]
            abstract = item.get("abstract", "")
            records.append((uid, f"{title} {title} {abstract}"))
            rows.append((pid, uid, title, item["url"], Jsonb(item), title, abstract))
        projection = vectors.Projection.fit([text for _, text in records])
        vectors.index(api, collection, projection, records)
        db.execute("DELETE FROM kb.model")
        db.execute("DELETE FROM kb.paper")
        with db.cursor() as cur:
            cur.executemany(
                """INSERT INTO kb.paper VALUES (%s,%s,%s,%s,%s,
                setweight(to_tsvector('english',%s),'A') || setweight(to_tsvector('english',%s),'B'))""",
                rows,
            )
            cur.executemany(
                "INSERT INTO kb.model VALUES (%s,%s,%s,%s,%s)",
                ((i, *row[:4]) for i, row in enumerate(models)),
            )
            cur.executemany(
                "INSERT INTO kb.citation VALUES (%s,%s,%s,%s)",
                (
                    (i, pid, *link)
                    for i, row in enumerate(models)
                    for pid, link in sorted(row[4].items())
                    if pid in papers
                ),
            )
            ids = {(row[0], row[1]): i for i, row in enumerate(models)}
            cur.executemany(
                "INSERT INTO kb.study_evidence VALUES (%s,%s,%s,%s)",
                (
                    (ids[lib, model], pid, key, Jsonb(card))
                    for (lib, model, pid, key), card in cards.items()
                ),
            )
        terminology.annotate(db)
        db.execute(
            """INSERT INTO kb.catalog VALUES (true,%s,%s,%s) ON CONFLICT(singleton)
                      DO UPDATE SET fingerprint=excluded.fingerprint,collection=excluded.collection,projection=excluded.projection""",
            (fingerprint, collection, projection.dump()),
        )
        return collection


_projection = (None, None)


def projection(db, collection):
    global _projection
    generation, loaded = _projection
    if generation != collection:
        (blob,) = db.execute(
            "SELECT projection FROM kb.catalog WHERE collection=%s", (collection,)
        ).fetchone()
        loaded = vectors.Projection.load(blob)
        _projection = (collection, loaded)
    return loaded


def ranked_papers(db, query, mode="graph", limit=24, diagnostics=None):
    lexical = [
        r[0]
        for r in db.execute(
            """
        SELECT pid FROM kb.paper, websearch_to_tsquery('english',%s) q WHERE terms @@ q
        ORDER BY ts_rank_cd(terms,q) DESC,pid LIMIT %s
    """,
            (query, limit),
        )
    ]
    if mode == "lexical":
        return lexical, {}
    state = db.execute("SELECT collection FROM kb.catalog").fetchone()
    if not state:
        raise CatalogUnavailable("No published scientific catalogue")
    (collection,) = state
    vector_status = "ready"
    try:
        with vectors.client() as api:
            ids = vectors.nearest(api, collection, projection(db, collection).vector(query), limit)
    except httpx.HTTPError:
        # Benchmarks and blinded comparisons must measure the method they advertise.
        if diagnostics is None:
            raise
        vector_status, ids = "unavailable", []
    mapped = dict(
        db.execute("SELECT point::text,pid FROM kb.paper WHERE point=ANY(%s::uuid[])", (ids,))
    )
    dense = [mapped[uid] for uid in ids if uid in mapped]
    graph, status = knowledge_graph.paths(db, query) if mode == "graph" else ({}, "disabled")
    if diagnostics is not None:
        diagnostics["graph_status"] = status
        diagnostics["vector_status"] = vector_status
    ranks = Counter()
    for results in (lexical, dense, graph):
        for i, pid in enumerate(results):
            ranks[pid] += 1 / (60 + i + 1)
    return sorted(ranks, key=lambda pid: (-ranks[pid], pid))[:limit], graph


def hydrate(db, ids, graph, ranked):
    if not ids:
        return []
    found = {
        i: {"library": lib, "model": model, "source": source, "references": []}
        for i, lib, model, source in db.execute(
            "SELECT id,library,model,source FROM kb.model WHERE id=ANY(%s)", (ids,)
        )
    }
    studies = {}
    for i, pid, card in db.execute(
        "SELECT model_id,pid,card FROM kb.study_evidence WHERE model_id=ANY(%s) ORDER BY study_id",
        (ids,),
    ):
        studies.setdefault((i, pid), []).append(card)
    for i, pid, meta, relation, source in db.execute(
        """
        SELECT c.model_id,c.pid,p.metadata,c.relation,c.source FROM kb.citation c JOIN kb.paper p USING(pid)
        WHERE c.model_id=ANY(%s) ORDER BY c.model_id,c.pid
    """,
        (ids,),
    ):
        citation = {**meta, "id": pid, "relation": relation, "source": source}
        citation["studies"] = studies.get((i, pid)) or [
            evidence.unreviewed(found[i]["library"], found[i]["model"], pid, meta["title"])
        ]
        if pid in graph:
            citation["concept_path"] = graph[pid]
        found[i]["references"].append(citation)
    order = {pid: n for n, pid in enumerate(ranked)}
    for item in found.values():
        item["references"].sort(key=lambda ref: order.get(ref["id"], len(order)))
    return [found[i] for i in ids]


def retrieve(db, goal, query="", limit=8, *, mode="graph", model_only=False, diagnostics=None):
    query = query.strip()[:160]
    if not query:
        wanted = DEFAULTS.get(goal, [])
        ids = [
            r[0]
            for r in db.execute(
                """SELECT id FROM kb.model WHERE goal=%s AND model=ANY(%s)
                ORDER BY array_position(%s::text[],model) LIMIT %s""",
                (goal, wanted, wanted, limit),
            )
        ]
        return hydrate(db, ids, {}, [])
    # Exact identifiers and identifier prefixes take priority over topical similarity.
    exact = db.execute(
        """
        SELECT id,goal FROM kb.model WHERE starts_with(lower(model),lower(%s))
        ORDER BY (lower(model)=lower(%s)) DESC,length(model),model,library
    """,
        (query, query),
    ).fetchall()
    if exact or model_only:
        return hydrate(db, [i for i, g in exact if goal == "all" or g == goal][:limit], {}, [])
    if not vectors.tokens(query):
        return []
    ranked, graph = ranked_papers(db, query, mode, diagnostics=diagnostics)
    ids = [
        r[0]
        for r in db.execute(
            """
        SELECT m.id FROM unnest(%s::text[]) WITH ORDINALITY p(pid,pos)
        JOIN kb.citation c ON c.pid=p.pid JOIN kb.model m ON m.id=c.model_id
        WHERE m.goal=%s OR %s='all' GROUP BY m.id
        ORDER BY min(p.pos), (position('.' in m.model)>0), length(m.model),m.model,m.library LIMIT %s
    """,
            (ranked, goal, goal, limit),
        )
    ]
    return hydrate(db, ids, graph, ranked)
