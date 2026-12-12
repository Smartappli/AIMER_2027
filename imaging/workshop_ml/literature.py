"""Concurrent discovery of public citations with the LangChain integrations."""

import asyncio
import json
import os
import re
import threading
import time
from functools import lru_cache
from urllib.parse import quote

import arxiv
import httpx
from langchain_community.retrievers import ArxivRetriever, PubMedRetriever
from langchain_core.documents import Document
from requests.adapters import HTTPAdapter

from langchain_scientific_literature import DOAJRetriever, EuropePMCRetriever, OpenAlexRetriever
from langchain_scientific_literature.base import normalize_doi
from langchain_scientific_literature.europepmc import journal_query
from langchain_scientific_literature.openalex import JOURNAL_FILTERS

from .catalog import publication_url
from .guardrails import append_bounded, safe_title

TOPICS = {
    "count": "object detection counting in medical images",
    "classification": "medical image classification",
    "segmentation": "medical image segmentation",
}
JOURNAL_RETRIEVERS = {
    "europepmc": EuropePMCRetriever,
    "doaj": DOAJRetriever,
    "openalex": OpenAlexRetriever,
}
LABELS = {
    "arxiv": "arXiv",
    "pubmed": "PubMed",
    "europepmc": "Europe PMC",
    "doaj": "DOAJ",
    "openalex": "OpenAlex",
}
LOCKS = {source: threading.Lock() for source in LABELS}
MAX_RESULTS = 4
MAX_FEED_BYTES = 2 * 1024 * 1024


def search_criteria(source, query):
    return {
        "query": journal_query(query) if source == "europepmc" else query,
        "filters": list(JOURNAL_FILTERS) if source == "openalex" else [],
    }


def bounded_body(chunks, limit):
    body = bytearray()
    for chunk in chunks:
        append_bounded(body, chunk, limit)
    return bytes(body)


class TimedAdapter(HTTPAdapter):
    def send(self, request, **kwargs):
        kwargs["timeout"] = (3, 8)
        with super().send(request, **kwargs) as response:
            # arxiv.py consumes Response.content after the transport returns.
            response._content = bounded_body(response.iter_content(64 * 1024), MAX_FEED_BYTES)
        return response


@lru_cache(maxsize=1)
def arxiv_client():
    client = arxiv.Client(page_size=MAX_RESULTS, num_retries=0)
    client._session.mount("https://", TimedAdapter())
    return client


class PublicArxiv(ArxivRetriever):
    recent: bool = False

    def _fetch_results(self, query):
        # The integration's legacy Search.results API was removed in arxiv.py 4.
        order = (
            arxiv.SortCriterion.LastUpdatedDate if self.recent else arxiv.SortCriterion.Relevance
        )
        return arxiv_client().results(
            arxiv.Search(query=query, max_results=self.top_k_results, sort_by=order)
        )

    def get_summaries_as_docs(self, query):
        # Atom published is the first submission. The upstream summary maps updated to Published.
        return [
            Document(
                page_content=result.summary,
                metadata={
                    "Entry ID": result.entry_id,
                    "Published": result.published.date(),
                    "Updated": result.updated.date(),
                    "Title": result.title,
                    "Authors": ", ".join(author.name for author in result.authors),
                    **({"doi": result.doi} if self.load_all_available_meta and result.doi else {}),
                },
            )
            for result in self._fetch_results(query)
        ]


class PublicPubMed(PubMedRetriever):
    recent: bool = False

    def lazy_load(self, query):
        # Bound both HTTP calls, batch EFetch and let LangChain parse each record.
        with httpx.Client(timeout=5) as api:
            with api.stream(
                "GET",
                self.base_url_esearch,
                params={
                    "db": "pubmed",
                    "term": query,
                    "retmode": "json",
                    "retmax": self.top_k_results,
                    **({"sort": "pub date"} if self.recent else {}),
                },
            ) as response:
                response.raise_for_status()
                search = json.loads(bounded_body(response.iter_bytes(), 64 * 1024))
            ids = [
                uid
                for uid in search["esearchresult"]["idlist"]
                if isinstance(uid, str) and re.fullmatch(r"[0-9]{1,9}", uid)
            ][: self.top_k_results]
            if not ids:
                return
            with api.stream(
                "GET",
                self.base_url_efetch,
                params={"db": "pubmed", "retmode": "xml", "id": ",".join(ids)},
            ) as response:
                response.raise_for_status()
                xml = bounded_body(response.iter_bytes(), MAX_FEED_BYTES)
            articles = (self.parse(xml).get("PubmedArticleSet") or {}).get("PubmedArticle", [])
            for article in articles if isinstance(articles, list) else [articles]:
                pmid = article["MedlineCitation"]["PMID"]
                uid = pmid["#text"] if isinstance(pmid, dict) else pmid
                if uid in ids:
                    yield self._parse_article(uid, {"PubmedArticleSet": {"PubmedArticle": article}})


def published_date(value):
    value = str(value)
    return value if re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", value) else ""


def enabled_sources():
    configured = os.getenv("LITERATURE_SOURCES", "arxiv,pubmed")
    return tuple(
        dict.fromkeys(
            name
            for raw in configured.split(",")
            if (name := raw.strip().lower()) in LABELS or name == "crossref"
        )
    )


def journal_citations(source, query, recent):
    results = {}
    retriever = JOURNAL_RETRIEVERS[source](top_k=MAX_RESULTS, recent=recent)
    for doc in retriever.invoke(query, config={"callbacks": []}):
        meta = doc.metadata
        if not safe_title(meta.get("title")):
            continue
        doi = normalize_doi(meta.get("doi"))
        pmid = meta.get("pmid") or ""
        if re.fullmatch(r"[1-9][0-9]{0,8}", pmid):
            pid = "pmid:" + pmid
        elif doi:
            pid = "https://doi.org/" + quote(doi, safe="/")
        else:
            pid = meta["url"]
        results[pid] = {
            "id": pid,
            "source": source,
            "source_id": meta["source_id"],
            "title": meta["title"],
            "url": meta["url"],
            "published": published_date(meta.get("published", "")),
            "doi": doi,
            "editorial_status": meta["editorial_status"],
        }
    return list(results.values())


@lru_cache(maxsize=128)
def citations(source, query, hour, *, recent=False):
    if source in JOURNAL_RETRIEVERS:
        return journal_citations(source, query, recent)
    if source not in ("arxiv", "pubmed"):
        raise ValueError("Unknown topic search provider")
    retriever = (
        PublicArxiv(
            top_k_results=MAX_RESULTS,
            get_full_documents=False,
            recent=recent,
            load_all_available_meta=recent,
        )
        if source == "arxiv"
        else PublicPubMed(top_k_results=MAX_RESULTS, recent=recent)
    )
    found = {}
    for doc in retriever.invoke(query, config={"callbacks": []}):
        meta = doc.metadata
        published = published_date(meta.get("Published", ""))
        version = {}
        if source == "arxiv":
            match = re.fullmatch(
                r"https?://arxiv\.org/abs/([a-z]+(?:[.-][a-z]+)*/\d{7}|\d{4}\.\d{4,5})(v\d+)?",
                meta.get("Entry ID", ""),
            )
            if not match:
                if not meta and doc.page_content.startswith("Arxiv exception"):
                    raise RuntimeError("arXiv unavailable")
                continue
            pid = match[1]
            version = {
                "first_submitted": published,
                "updated": published_date(meta.get("Updated", "")),
                "revision": match[2] or "",
            }
            if match[2]:
                version["revision_url"] = publication_url(pid + match[2])
            if recent:
                version["doi"] = meta.get("doi") or ""
        else:
            uid = str(meta.get("uid", ""))
            if not re.fullmatch(r"[0-9]{1,9}", uid):
                continue
            pid = "pmid:" + uid
        title = meta.get("Title")
        if safe_title(title):
            found[pid] = {
                "id": pid,
                "title": " ".join(title.split())[:600],
                "url": publication_url(pid),
                "source": source,
                "published": published,
                **version,
            }
    return list(found.values())


def guarded_search(source, query):
    lock = LOCKS[source]
    if not lock.acquire(blocking=False):
        return {"source": source, "status": "busy", "publications": []}
    try:
        papers = citations(source, query, int(time.time() // 3600))
        return {"source": source, "status": "ok", "publications": papers}
    finally:
        lock.release()


async def search_source(source, query):
    try:
        async with asyncio.timeout(12):
            return await asyncio.to_thread(guarded_search, source, query)
    except Exception:
        # Remote integrations have independent exception types. No raw queries enter error logs.
        return {"source": source, "status": "unavailable", "publications": []}


def public_query(descriptors):
    if descriptors.get("literature_scope") == "local" or os.getenv("LITERATURE_LIVE", "1") != "1":
        return ""
    return descriptors.get("public_query", "") or TOPICS.get(descriptors["goal"], "")
