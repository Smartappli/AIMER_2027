"""Discover journal articles and article-level DOAJ indexing through OpenAlex."""

import os
import re
from collections.abc import Iterator

import httpx
from langchain_core.documents import Document
from pydantic import Field, SecretStr

from .base import ScientificRetriever, clean_text, normalize_doi

JOURNAL_FILTERS = ("type:article", "primary_location.source.type:journal")


def _abstract(inverted_index: dict | None) -> str:
    if not isinstance(inverted_index, dict):
        return ""
    # Bound expansion: the wire format can repeat one long token at many positions.
    words = {}
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        token = word[:256]
        for position in positions:
            if type(position) is int and 0 <= position < 4096:
                words[position] = token
    return clean_text(" ".join(words[index] for index in sorted(words))[:32000])


class OpenAlexRetriever(ScientificRetriever):
    """Search the first page anonymously or with an optional OpenAlex bearer token."""

    api_key: SecretStr | None = Field(default=None, exclude=True, repr=False)

    def search(self, client: httpx.Client, query: str) -> Iterator[Document]:
        params = {
            "search": query,
            "filter": ",".join(JOURNAL_FILTERS),
            "per_page": self.top_k,
            "select": (
                "id,title,doi,ids,indexed_in,is_retracted,publication_date,"
                "publication_year,abstract_inverted_index"
            ),
        }
        if self.recent:
            params["sort"] = "publication_date:desc"
        token = self.api_key.get_secret_value() if self.api_key else os.getenv("OPENALEX_API_KEY")
        payload = self.get_json(
            client,
            "https://api.openalex.org/works",
            params=params,
            headers={"Authorization": f"Bearer {token}"} if token else None,
        )
        for work in payload["results"][: self.top_k]:
            work_id = re.fullmatch(r"https://openalex\.org/(W[0-9]+)", work.get("id") or "")
            title = clean_text(work.get("title"))
            if not work_id or not title:
                continue
            ids = work.get("ids") or {}
            pmid = re.fullmatch(
                r"(?:https?://pubmed\.ncbi\.nlm\.nih\.gov/)?([0-9]{1,9})/?",
                ids.get("pmid") or "",
            )
            status = "journal_article"
            if work.get("is_retracted") is True:
                status = "retracted"
            elif "doaj" in (work.get("indexed_in") or []):
                status = "doaj_indexed"
            yield Document(
                page_content=_abstract(work.get("abstract_inverted_index")) or title,
                metadata={
                    "title": title,
                    "doi": normalize_doi(work.get("doi") or ids.get("doi")),
                    "pmid": pmid[1] if pmid else "",
                    "source_id": work_id[1],
                    "published": str(
                        work.get("publication_date") or work.get("publication_year") or ""
                    ),
                    "url": work_id[0],
                    "source": "openalex",
                    "editorial_status": status,
                },
            )
