"""Shared HTTP limits and metadata normalization for scholarly retrievers."""

import json
import re
import time
from abc import abstractmethod
from collections.abc import Iterable
from html.parser import HTMLParser
from urllib.parse import unquote

import httpx
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from pydantic import Field


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    parser = _TextParser()
    parser.feed(value)
    parser.close()
    return " ".join(" ".join(parser.parts).split())


def normalize_doi(value: object) -> str:
    if not isinstance(value, str):
        return ""
    doi = value.strip().casefold()
    if re.match(r"https?://(?:dx\.)?doi\.org/", doi):
        doi = unquote(doi.split("/", 3)[-1]).casefold()
    doi = doi.removeprefix("doi:").strip()
    return doi if re.fullmatch(r"10\.\d{4,9}/[^\s<>\\\x00-\x1f\x7f]{1,200}", doi) else ""


class ScientificRetriever(BaseRetriever):
    """Return bounded public metadata results through LangChain's retriever API."""

    top_k: int = Field(default=4, ge=1, le=50)
    recent: bool = False

    @staticmethod
    def get_json(client: httpx.Client, url: str, params=None, *, headers=None):
        deadline = time.monotonic() + 10
        data = bytearray()
        with client.stream("GET", url, params=params, headers=headers) as response:
            response.raise_for_status()
            for block in response.iter_bytes(65536):
                if time.monotonic() > deadline:
                    raise TimeoutError("Scholarly metadata download timed out")
                if len(data) + len(block) > 2 * 1024**2:
                    raise ValueError("Scholarly metadata response exceeds 2 MiB")
                data.extend(block)
        return json.loads(data)

    @abstractmethod
    def search(self, client: httpx.Client, query: str) -> Iterable[Document]:
        """Search the provider with a bounded HTTP client."""

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        query = query.strip()
        if not query:
            return []
        if len(query) > 1024:
            raise ValueError("Search query exceeds 1024 characters")
        with httpx.Client(timeout=httpx.Timeout(6, connect=3), follow_redirects=False) as client:
            return list(self.search(client, query))[: self.top_k]
