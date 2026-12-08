"""Study-specific evidence, attributed to the exact publication and catalogue model."""

import json
import re
from functools import lru_cache
from pathlib import Path

FIELDS = ("annotations", "population", "metrics", "external_validation")
ARXIV_ID = re.compile(r"[0-9]{4}\.[0-9]{4,5}")
SOURCES = Path(__file__).resolve().parents[1] / "evidence" / "study-cards.json"


def read_cards(papers, models, path=SOURCES):
    """Resolve reviewed passages and study bindings before either store is published."""
    registry = {(lib, name): links for lib, name, _, _, links in models}
    cards = {}
    for paper in json.loads(path.read_text(encoding="utf-8")):
        pid, version = paper["id"], paper["version"]
        if not ARXIV_ID.fullmatch(pid) or not re.fullmatch(r"v[1-9][0-9]*", version):
            raise ValueError("A versioned arXiv publication is required")
        url = f"https://arxiv.org/abs/{pid}"
        papers.setdefault(
            pid, {"title": paper["title"], "url": url, "source": "arxiv", "version": version}
        )
        passages = {}
        for key, (page, locator, quote) in paper["passages"].items():
            if type(page) is not int or page < 1 or not quote.strip() or not locator.strip():
                raise ValueError("Invalid source passage")
            passages[key] = {
                "id": key,
                "quote": quote,
                "locator": locator,
                "page": page,
                "url": f"https://arxiv.org/pdf/{pid}{version}#page={page}",
            }
        for study in paper["studies"]:
            lib, model = study["model"]
            key = (lib, model, pid, study["id"])
            if key in cards or (lib, model) not in registry:
                raise ValueError("Duplicate study or unknown model")
            registry[lib, model].setdefault(pid, ("evaluation-study", url))
            if set(study["fields"]) != set(FIELDS):
                raise ValueError("All four study fields must be assessed")
            fields = {}
            for name in FIELDS:
                claim = study["fields"][name]
                if claim is None:
                    fields[name] = {"status": "not_documented"}
                    continue
                value, anchors = claim
                if not value.strip() or not anchors or not all(a in passages for a in anchors):
                    raise ValueError("Every reported finding requires a source passage")
                fields[name] = {
                    "status": "reported",
                    "value": value,
                    "passages": [passages[a] for a in anchors],
                }
            cards[key] = {
                "id": study["id"],
                "title": study["title"],
                "publication_id": pid,
                "version": version,
                "library": lib,
                "model": model,
                "reviewed": True,
                "fields": fields,
            }
    return cards


def unreviewed(library, model, pid, title):
    return {
        "id": "publication",
        "publication_id": pid,
        "library": library,
        "model": model,
        "title": title,
        "reviewed": False,
        "fields": {f: {"status": "not_reviewed"} for f in FIELDS},
    }


@lru_cache(maxsize=1)
def approved_cards():
    source = json.loads(SOURCES.read_text(encoding="utf-8"))
    models = {tuple(study["model"]) for paper in source for study in paper["studies"]}
    return read_cards({}, [(library, name, "", "", {}) for library, name in models])


def bound_studies(candidate, reference):
    library, model, pid = candidate["library"], candidate["model"], reference["id"]
    cards = []
    studies = reference.get("studies", [])
    for card in studies if isinstance(studies, list) else ():
        if not isinstance(card, dict) or not isinstance(card.get("id"), str):
            continue
        key = (library, model, pid, card["id"])
        approved = approved_cards().get(key)
        if approved and card == approved:
            cards.append(approved)
    return cards


def verified_cards(candidate):
    """A model-family, validation-method or live discovery alone cannot support a claim."""
    return [card for ref in candidate["references"] for card in bound_studies(candidate, ref)]


def study_lookup(db, goal, query, limit=3):
    from .retrieval import hydrate

    rows = db.execute(
        """
        SELECT s.model_id FROM kb.study_evidence s JOIN kb.model m ON m.id=s.model_id
        JOIN kb.paper p ON p.pid=s.pid, websearch_to_tsquery('english',%s) q
        WHERE (m.goal=%s OR %s='all') AND (p.terms || to_tsvector('english',s.card->>'title')) @@ q
        GROUP BY s.model_id ORDER BY max(ts_rank(p.terms || to_tsvector('english',s.card->>'title'),q)) DESC,s.model_id LIMIT %s
    """,
        (query, goal, goal, limit),
    )
    return hydrate(db, [i for (i,) in rows], {}, [])
