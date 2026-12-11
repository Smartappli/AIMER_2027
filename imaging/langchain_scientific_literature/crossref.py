"""Find Crossref updates pointing to a particular work."""

import re
from collections.abc import Iterator
from urllib.parse import quote

import httpx
from langchain_core.documents import Document

from .base import ScientificRetriever, clean_text, normalize_doi


def _update_date(updated: dict | None) -> str:
    if not isinstance(updated, dict):
        return ""
    date_time = updated.get("date-time") or ""
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T.*", date_time):
        return date_time[:10]
    parts = updated.get("date-parts") or []
    if not parts or not isinstance(parts[0], list):
        return ""
    values = parts[0]
    if not 1 <= len(values) <= 3 or not all(type(value) is int for value in values):
        return ""
    return "-".join(f"{value:02d}" for value in values)


def _incoming_updates(record: dict) -> Iterator[tuple[str, str, str, str]]:
    # Crossmark puts incoming notices in updated-by. The reverse, update-to,
    # identifies works updated by this record when the record itself is a notice.
    for update in record.get("updated-by") or []:
        if isinstance(update, dict):
            yield (
                normalize_doi(update.get("DOI")),
                clean_text(update.get("type")) or "update",
                clean_text(update.get("source")),
                _update_date(update.get("updated")),
            )
    relations = record.get("relation") or {}
    for link in relations.get("is-replaced-by") or []:
        if isinstance(link, dict) and link.get("id-type") == "doi":
            yield (
                normalize_doi(link.get("id")),
                "replacement",
                clean_text(link.get("asserted-by")),
                "",
            )


class CrossrefUpdatesRetriever(ScientificRetriever):
    """Return registered notices for an original DOI; coverage depends on deposits."""

    def search(self, client: httpx.Client, query: str) -> Iterator[Document]:
        original = normalize_doi(query)
        if not original:
            raise ValueError("A valid DOI is required for a Crossref update lookup")
        try:
            payload = self.get_json(
                client, "https://api.crossref.org/works/" + quote(original, safe="")
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                return
            raise
        record = payload["message"]
        if normalize_doi(record.get("DOI")) != original:
            return
        notices = {}
        for doi, update_type, source, published in _incoming_updates(record):
            if not doi:
                continue
            key = doi, update_type
            if key not in notices:
                title = f"Crossref {update_type} for {original}"
                notices[key] = Document(
                    page_content=title,
                    metadata={
                        "title": title,
                        "doi": doi,
                        "original_doi": original,
                        "source_id": doi,
                        "update_type": update_type,
                        "update_sources": [],
                        "published": published,
                        "url": "https://doi.org/" + quote(doi, safe="/"),
                        "source": "crossref",
                    },
                )
            meta = notices[key].metadata
            if source and source not in meta["update_sources"]:
                meta["update_sources"].append(source)
            if not meta["published"]:
                meta["published"] = published
        documents = list(notices.values())
        # A long correction history must not push an explicit retraction past top_k.
        documents.sort(
            key=lambda doc: (
                doc.metadata["update_type"] == "retraction",
                doc.metadata["published"] if self.recent else "",
            ),
            reverse=True,
        )
        yield from documents[: self.top_k]
