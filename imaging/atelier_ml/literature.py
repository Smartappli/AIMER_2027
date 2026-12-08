"""Concurrent discovery of public citations with the LangChain integrations."""

import asyncio
import os
import re
import threading
import time
from functools import lru_cache

import arxiv
import httpx
from langchain_community.retrievers import ArxivRetriever, PubMedRetriever
from requests.adapters import HTTPAdapter

from .catalog import publication_url
from .guardrails import safe_title

TOPICS = {
    "count": "object detection counting in medical images",
    "classification": "medical image classification",
    "segmentation": "medical image segmentation",
}
LOCKS = {source: threading.Lock() for source in ("arxiv", "pubmed")}
MAX_RESULTS = 4


class TimedAdapter(HTTPAdapter):
    def send(self, request, **kwargs):
        kwargs["timeout"] = (3, 8)
        return super().send(request, **kwargs)


@lru_cache(maxsize=1)
def arxiv_client():
    client = arxiv.Client(page_size=MAX_RESULTS, num_retries=0)
    client._session.mount("https://", TimedAdapter())
    return client


class PublicArxiv(ArxivRetriever):
    def _fetch_results(self, query):
        # The integration's legacy Search.results API was removed in arxiv.py 4.
        return arxiv_client().results(arxiv.Search(query=query, max_results=self.top_k_results))


class PublicPubMed(PubMedRetriever):
    def lazy_load(self, query):
        # Bound both HTTP calls, batch EFetch and let LangChain parse each record.
        with httpx.Client(timeout=5) as api:
            response = api.get(
                self.base_url_esearch,
                params={
                    "db": "pubmed",
                    "term": query,
                    "retmode": "json",
                    "retmax": self.top_k_results,
                },
            )
            response.raise_for_status()
            ids = [
                uid
                for uid in response.json()["esearchresult"]["idlist"]
                if re.fullmatch(r"[0-9]{1,9}", uid)
            ]
            if not ids:
                return
            response = api.get(
                self.base_url_efetch, params={"db": "pubmed", "retmode": "xml", "id": ",".join(ids)}
            )
            response.raise_for_status()
            articles = (self.parse(response.text).get("PubmedArticleSet") or {}).get(
                "PubmedArticle", []
            )
            for article in articles if isinstance(articles, list) else [articles]:
                pmid = article["MedlineCitation"]["PMID"]
                uid = pmid["#text"] if isinstance(pmid, dict) else pmid
                if uid in ids:
                    yield self._parse_article(uid, {"PubmedArticleSet": {"PubmedArticle": article}})


def published_date(value):
    value = str(value)
    return value if re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", value) else ""


@lru_cache(maxsize=128)
def citations(source, query, hour):
    retriever = (
        PublicArxiv(top_k_results=MAX_RESULTS, get_full_documents=False)
        if source == "arxiv"
        else PublicPubMed(top_k_results=MAX_RESULTS)
    )
    found = {}
    for doc in retriever.invoke(query, config={"callbacks": []}):
        meta = doc.metadata
        if source == "arxiv":
            match = re.fullmatch(
                r"https?://arxiv\.org/abs/([a-z]+(?:[.-][a-z]+)*/\d{7}|\d{4}\.\d{4,5})(?:v\d+)?",
                meta.get("Entry ID", ""),
            )
            if not match:
                if not meta and doc.page_content.startswith("Arxiv exception"):
                    raise RuntimeError("arXiv unavailable")
                continue
            pid = match[1]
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
                "published": published_date(meta.get("Published", "")),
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
    if os.getenv("LITERATURE_LIVE", "1") != "1":
        return ""
    return descriptors.get("public_query", "") or TOPICS.get(descriptors["goal"], "")
