import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from langchain_core.documents import Document

from workshop_ml import agents, knowledge, literature


class JournalDiscoveryTests(unittest.TestCase):
    def test_configured_providers_dispatch_independently(self):
        configured = {"LITERATURE_LIVE": "1", "LITERATURE_SOURCES": "doaj, crossref,openalex,doaj"}
        doaj = {"source": "doaj", "status": "ok", "publications": []}
        with (
            patch.dict(os.environ, configured),
            patch.object(knowledge.catalogue_agent, "ainvoke", new_callable=AsyncMock) as local,
            patch.object(agents.SEARCH_AGENTS["doaj"], "ainvoke", return_value=doaj) as search,
            patch.object(agents.SEARCH_AGENTS["openalex"], "ainvoke", side_effect=TimeoutError),
        ):
            local.return_value = ([], {})
            result = asyncio.run(knowledge.retrieve_public({"goal": "segmentation"}))
            self.assertEqual(
                result["literature"],
                [
                    doaj,
                    {
                        "source": "openalex",
                        "status": "unavailable",
                        "publications": [],
                        "limit": 4,
                        "attempts": [],
                    },
                ],
            )
            search.assert_awaited_once_with("medical image segmentation")
            with patch.dict(os.environ, {"LITERATURE_LIVE": "0"}):
                result = asyncio.run(knowledge.retrieve_public({"goal": "segmentation"}))
                self.assertEqual(result["literature"], [])
                search.assert_awaited_once()

    def test_private_topic_never_reaches_journal_services(self):
        with patch.object(literature, "search_source", new_callable=AsyncMock) as fetch:
            for name in literature.JOURNAL_RETRIEVERS:
                result = asyncio.run(
                    agents.SEARCH_AGENTS[name].ainvoke("private cohort identifier")
                )
                self.assertEqual(result["status"], "local_only")
                self.assertEqual(result["attempts"], [])
            fetch.assert_not_awaited()

    def test_reported_strategies_match_journal_requests_and_cached_results(self):
        requests = []
        client = httpx.Client

        def respond(request):
            requests.append(request)
            return httpx.Response(200, json={"resultList": {"result": []}, "results": []})

        def transport(**kwargs):
            return client(transport=httpx.MockTransport(respond), **kwargs)

        literature.citations.cache_clear()
        self.addCleanup(literature.citations.cache_clear)
        with (
            patch.object(httpx, "Client", side_effect=transport),
            patch.object(literature.time, "time", return_value=3600),
            patch.dict(os.environ, {"OPENALEX_API_KEY": "private-credential"}),
        ):
            for name in ("doaj", "europepmc", "openalex"):
                with self.subTest(source=name):
                    requests.clear()
                    agent = agents.SEARCH_AGENTS[name]
                    result = asyncio.run(agent.ainvoke("polyp segmentation"))
                    self.assertEqual(len(result["attempts"]), 2)
                    self.assertEqual(len(requests), 2)
                    for attempt, request in zip(result["attempts"], requests, strict=True):
                        params = request.url.params
                        expected_filters = []
                        if name == "europepmc":
                            self.assertEqual(attempt["query"], params["query"])
                            self.assertIn('PUB_TYPE:"Journal Article"', attempt["query"])
                        elif name == "doaj":
                            self.assertEqual(attempt["query"], request.url.path.rsplit("/", 1)[1])
                        else:
                            self.assertEqual(attempt["query"], params["search"])
                            expected_filters = params["filter"].split(",")
                        self.assertEqual(attempt["filters"], expected_filters)
                        self.assertEqual(attempt["count"], 0)
                    self.assertNotIn("private-credential", str(result))
                    self.assertEqual(asyncio.run(agent.ainvoke("polyp segmentation")), result)
                    self.assertEqual(len(requests), 2)

    def test_busy_provider_records_one_attempt_without_a_count(self):
        with literature.LOCKS["pubmed"], patch.object(literature, "citations") as fetch:
            result = asyncio.run(agents.pubmed_agent.ainvoke("polyp segmentation"))
        self.assertEqual(result["status"], "busy")
        (attempt,) = result["attempts"]
        self.assertEqual((attempt["strategy"], attempt["status"]), ("precise", "busy"))
        self.assertNotIn("count", attempt)
        fetch.assert_not_called()

    def test_citations_preserve_provenance_and_stable_ids(self):
        metadata = {
            "title": "Public segmentation study",
            "url": "https://doaj.org/article/" + "a" * 32,
            "source": "doaj",
            "source_id": "a" * 32,
            "editorial_status": "doaj_indexed",
            "doi": "10.1234/Article#1",
            "published": "2026",
            "pmid": "",
        }
        cases = [
            ({}, "https://doi.org/10.1234/article%231"),
            ({"pmid": "123"}, "pmid:123"),
            ({"doi": ""}, metadata["url"]),
        ]
        for fields, expected in cases:
            doc = Document(page_content="Abstract", metadata={**metadata, **fields})
            bad = Document(page_content="invalid", metadata={**metadata, "title": ""})
            with patch.object(
                literature.JOURNAL_RETRIEVERS["doaj"], "invoke", return_value=[bad, doc, doc]
            ):
                papers = literature.journal_citations("doaj", "segmentation", False)
            self.assertEqual(len(papers), 1)
            self.assertEqual(papers[0]["id"], expected)
            self.assertEqual(papers[0]["editorial_status"], "doaj_indexed")
            self.assertEqual(papers[0]["source_id"], metadata["source_id"])
