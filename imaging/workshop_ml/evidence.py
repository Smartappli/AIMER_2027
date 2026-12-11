"""Study-specific evidence, attributed to the exact publication and catalogue model."""

from .study_cards import ARXIV_ID as ARXIV_ID
from .study_cards import (
    FIELDS,
    approved_cards,
)
from .study_cards import SOURCES as SOURCES
from .study_cards import metric_cells as metric_cells
from .study_cards import read_cards as read_cards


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


def table_pages(pid, revision, digest):
    pages = {}
    for card in approved_cards().values():
        if (card["publication_id"], card["version"], card["pdf_sha256"]) == (pid, revision, digest):
            for cell in card["fields"]["metrics"].get("cells", []):
                pages.setdefault(cell["page"], []).append(cell)
    return pages


def cell_id(digest, cell):
    return "/".join(
        str(v) for v in (digest, cell["page"], cell["table"], cell["row"], cell["column"])
    )


def metric_checks(db, matches):
    ids = {ref["id"] for candidate in matches for ref in candidate["references"]}
    hashes = {c["pdf_sha256"] for c in approved_cards().values() if c["publication_id"] in ids}
    if not hashes:
        return {}
    rows = db.execute(
        "SELECT sha256,definition,status,extractor FROM kb.metric_extraction WHERE sha256=ANY(%s)",
        (sorted(hashes),),
    )
    return {
        cell_id(digest, cell): (cell, status, extractor) for digest, cell, status, extractor in rows
    }


def checked_cell(cell, digest, checks):
    entry = checks.get(cell_id(digest, cell))
    if entry and entry[0] == cell:
        return cell | {"extraction_status": entry[1], "extractor": entry[2]}
    return cell


def comparable_metrics(matches, checks, *, studies=None, include_metric=None):
    """Compare source columns across verified cards, optionally limited by a study query."""
    if studies is None:
        studies = (card for match in matches for card in verified_cards(match))
    groups = {}
    for card in studies:
        for cell in card["fields"]["metrics"].get("cells", []):
            if include_metric and not include_metric(cell["name"]):
                continue
            key = (
                card["publication_id"],
                card["version"],
                card["pdf_sha256"],
                card["id"],
                cell["page"],
                cell["table"],
                cell["column"],
                cell["name"],
                tuple(cell["column_header"]),
                tuple(cell.get("group_header", ())),
                cell["row_header"][0],
            )
            rows = groups.setdefault(key, {})
            row_key = (cell["row"], card["library"], card["model"])
            rows[row_key] = (card, checked_cell(cell, card["pdf_sha256"], checks))

    comparisons = []
    for _, rows in sorted(groups.items()):
        if len({(library, model) for _, library, model in rows}) < 2:
            continue
        ordered = [rows[row_key] for row_key in sorted(rows)]
        first_card, first_cell = ordered[0]
        comparisons.append(
            {
                "title": first_card["title"],
                "publication": first_card["publication_id"] + first_card["version"],
                "metric": first_cell["name"],
                "column_label": first_cell["column_header"][1],
                "group_label": first_cell["group_header"][2]
                if first_cell.get("group_header")
                else "",
                "page": first_cell["page"],
                "table": first_cell["table"],
                "url": first_cell["url"],
                "rows": [
                    {
                        "library": card["library"],
                        "model": card["model"],
                        "variant": cell["row_header"][1],
                        "value": cell["value"],
                        "extraction_status": cell.get("extraction_status", ""),
                    }
                    for card, cell in ordered
                ],
            }
        )
    return comparisons


def display_checks(data, checks):
    """Attach machine observations after the catalogue's exact-card integrity check."""
    if not checks:
        return data

    def checked(card):
        metrics = card["fields"]["metrics"]
        if not metrics.get("cells"):
            return card
        cells = [checked_cell(cell, card["pdf_sha256"], checks) for cell in metrics["cells"]]
        return card | {"fields": card["fields"] | {"metrics": metrics | {"cells": cells}}}

    for candidate in data["matches"]:
        for ref in candidate["references"]:
            ref["studies"] = [checked(c) for c in ref["studies"]]
    for item in data.get("advice", {}).get("candidates", []):
        item["study"] = checked(item["study"])
        item["focus"] = item["study"]["fields"][data["advice"]["focus_field"]]
    return data


def bound_studies(candidate, reference):
    library, model, pid = candidate["library"], candidate["model"], reference["id"]
    cards = []
    studies = reference.get("studies", [])
    for card in studies if isinstance(studies, list) else ():
        if not isinstance(card, dict) or not isinstance(card.get("id"), str):
            continue
        key = (library, model, pid, card["id"])
        approved = approved_cards().get(key)
        if not approved:
            continue
        # A catalogue published before cell anchors existed can still identify its
        # exact reviewed source. Only the version-controlled copy supplies the anchors.
        original = {k: v for k, v in approved.items() if k != "pdf_sha256"}
        original["fields"] = approved["fields"] | {
            "metrics": {k: v for k, v in approved["fields"]["metrics"].items() if k != "cells"}
        }
        if card == approved or card == original:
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
