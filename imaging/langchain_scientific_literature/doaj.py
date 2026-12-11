"""Directory of Open Access Journals article API (https://doaj.org/api/v4/docs)."""

import re
from collections.abc import Iterator
from urllib.parse import quote

import httpx
from langchain_core.documents import Document

from .base import ScientificRetriever, clean_text, normalize_doi


class DOAJRetriever(ScientificRetriever):
    """Search article records deposited with the Directory of Open Access Journals."""

    def search(self, client: httpx.Client, query: str) -> Iterator[Document]:
        params = {"pageSize": self.top_k}
        if self.recent:
            params["sort"] = "index.date:desc"
        url = "https://doaj.org/api/v4/search/articles/" + quote(query, safe="")
        data = self.get_json(client, url, params)
        for record in data["results"][: self.top_k]:
            source_id = record.get("id") or ""
            article = record.get("bibjson") or {}
            title = clean_text(article.get("title"))
            if not title or not re.fullmatch(r"[0-9a-f]{32}", source_id):
                continue
            identifiers = {
                (entry.get("type") or "").lower(): entry.get("id")
                for entry in article.get("identifier") or []
            }
            pmid = str(identifiers.get("pmid") or "")
            year = str(article.get("year", ""))
            month = str(article.get("month", ""))
            published = year if re.fullmatch(r"[0-9]{4}", year) else ""
            if published and re.fullmatch(r"0?[1-9]|1[0-2]", month):
                published += "-" + month.zfill(2)
            yield Document(
                page_content=clean_text(article.get("abstract")) or title,
                metadata={
                    "source": "doaj",
                    "source_id": source_id,
                    "title": title,
                    "published": published,
                    "doi": normalize_doi(identifiers.get("doi")),
                    "pmid": pmid if re.fullmatch(r"[1-9][0-9]{0,8}", pmid) else "",
                    "url": f"https://doaj.org/article/{source_id}",
                    "editorial_status": "doaj_indexed",
                },
            )
