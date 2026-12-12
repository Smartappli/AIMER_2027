"""Build a CSL-JSON download from one displayed public provider response."""

import base64
import json
import re
from datetime import date


def issued_date(published):
    if not isinstance(published, str) or not re.fullmatch(
        r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", published
    ):
        return None
    parts = [int(value) for value in published.split("-")]
    try:
        date(*(parts + [1] * (3 - len(parts))))
    except ValueError:
        return None
    return {"date-parts": [parts]}


def citation_download(source):
    provider = source.get("source")
    if provider not in {"arxiv", "pubmed", "europepmc", "doaj", "openalex"}:
        return ""
    papers = source.get("publications")
    if source.get("status") != "ok" or not isinstance(papers, list) or not papers:
        return ""
    items = []
    for paper in papers:
        if not isinstance(paper, dict) or not all(
            isinstance(paper.get(k), str) and paper[k] for k in ("id", "title", "url")
        ):
            return ""
        kind = "document"
        if provider == "arxiv":
            kind = "article"
        elif paper.get("editorial_status") in {"journal_article", "doaj_indexed", "retracted"}:
            kind = "article-journal"
        item = {
            "id": paper["id"],
            "type": kind,
            "title": paper["title"],
            "URL": paper["url"],
            "source": provider,
        }
        if provider == "arxiv" and paper.get("revision_url") and paper.get("revision"):
            item.update(URL=paper["revision_url"], version=paper["revision"])
        if doi := paper.get("doi"):
            item["DOI"] = doi
        if pmid := re.fullmatch(r"pmid:([0-9]{1,9})", paper["id"]):
            item["PMID"] = pmid[1]
        # Older arXiv responses use the upstream revision date as "published".
        date_field = "first_submitted" if provider == "arxiv" else "published"
        if issued := issued_date(paper.get(date_field)):
            item["issued"] = issued
        if paper.get("editorial_status") == "retracted":
            item["status"] = "retracted"
        items.append(item)
    data = json.dumps(items, ensure_ascii=False, indent=2).encode("utf-8")
    return "data:application/json;base64," + base64.b64encode(data).decode("ascii")
