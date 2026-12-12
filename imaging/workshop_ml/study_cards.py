"""Read and validate the reviewed public model–study registry."""

import json
import re
from functools import lru_cache
from pathlib import Path

FIELDS = ("annotations", "population", "metrics", "external_validation")
ARXIV_ID = re.compile(r"[0-9]{4}\.[0-9]{4,5}")
# A full stop belongs to the number only when followed by a digit.
METRIC_NUMBER = re.compile(r"(?<![\d.+-])[+-]?\d+(?:\.\d+)?(?!\d|\.\d)")
SOURCES = Path(__file__).resolve().parents[1] / "evidence" / "study-cards.json"


def _validate_pdf_digest(digest):
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid source PDF SHA-256")


def metric_cells(study, passages, digest):
    """Validate a standalone study outside the publication loader."""
    _validate_pdf_digest(digest)
    return _metric_cells(study, passages)


def _metric_cells(study, passages):
    cells = []
    seen = set()
    claim = study["fields"]["metrics"]
    for cell in study.get("metric_cells", []):
        source = passages.get(cell["anchor"])
        row_header, column_header = cell["row_header"], cell["column_header"]
        group = cell.get("group_header")
        locations = (cell["table"], cell["row"], cell["column"], row_header[0], column_header[0])
        labels = [row_header[1], column_header[1], cell["name"]]
        if group:
            locations += tuple(group[:2])
            labels.append(group[2])
        if (
            not source
            or not claim
            or cell["anchor"] not in claim[1]
            or not all(type(n) is int and n > 0 for n in locations)
            or not all(isinstance(s, str) and s.strip() for s in labels)
            or cell["value"] not in METRIC_NUMBER.findall(source["quote"])
            or cell["value"] not in METRIC_NUMBER.findall(claim[0])
        ):
            raise ValueError("Invalid reviewed metric cell")
        key = (source["page"], cell["table"], cell["row"], cell["column"])
        if key in seen:
            raise ValueError("Duplicate reviewed metric cell")
        seen.add(key)
        cells.append(cell | {"page": source["page"], "url": source["url"]})
    if claim and not cells:
        raise ValueError("Reported metrics require reviewed table coordinates")
    return cells


def read_cards(papers, models, path=SOURCES):
    """Resolve reviewed passages and study bindings before either store is published."""
    registry = {(lib, name): links for lib, name, _, _, links in models}
    cards = {}
    for paper in json.loads(path.read_text(encoding="utf-8")):
        pid, version = paper["id"], paper["version"]
        if not ARXIV_ID.fullmatch(pid) or not re.fullmatch(r"v[1-9][0-9]*", version):
            raise ValueError("A versioned arXiv publication is required")
        _validate_pdf_digest(paper.get("pdf_sha256"))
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
            fields: dict[str, dict] = {}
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
                "pdf_sha256": paper["pdf_sha256"],
            }
            cells = _metric_cells(study, passages)
            if cells:
                fields["metrics"]["cells"] = cells
    return cards


@lru_cache(maxsize=1)
def approved_cards():
    source = json.loads(SOURCES.read_text(encoding="utf-8"))
    models = {tuple(study["model"]) for paper in source for study in paper["studies"]}
    return read_cards({}, [(library, name, "", "", {}) for library, name in models])
