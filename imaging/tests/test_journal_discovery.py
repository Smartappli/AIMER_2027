import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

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
                [doaj, {"source": "openalex", "status": "unavailable", "publications": []}],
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
            fetch.assert_not_awaited()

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
