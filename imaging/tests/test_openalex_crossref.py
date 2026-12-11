import os
import unittest
from unittest.mock import patch

import httpx

from langchain_scientific_literature.crossref import CrossrefUpdatesRetriever
from langchain_scientific_literature.openalex import OpenAlexRetriever


class OpenAlexTests(unittest.TestCase):
    def test_journal_search_reconstructs_abstract_and_distinguishes_article_indexing(self):
        first = {
            "id": "https://openalex.org/W123",
            "title": "Imaging cohorts",
            "doi": "https://doi.org/10.4321/EXAMPLE",
            "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/2345"},
            "indexed_in": ["doaj"],
            "publication_date": "2023-08-03",
            "abstract_inverted_index": {"cohort": [3], "A": [0, 2], "study.": [1]},
        }
        second = {
            "id": "https://openalex.org/W456",
            "title": "Journal-level DOAJ",
            "primary_location": {"source": {"is_in_doaj": True}},
            "publication_year": 2018,
        }

        def respond(request):
            self.assertEqual(request.url.host, "api.openalex.org")
            self.assertNotIn("Authorization", request.headers)
            self.assertEqual(request.url.params["per_page"], "2")
            self.assertEqual(request.url.params["sort"], "publication_date:desc")
            self.assertIn("primary_location.source.type:journal", request.url.params["filter"])
            return httpx.Response(200, json={"results": [first, second, first]})

        with (
            patch.dict(os.environ, {"OPENALEX_API_KEY": ""}),
            httpx.Client(transport=httpx.MockTransport(respond)) as client,
        ):
            articles = list(OpenAlexRetriever(top_k=2, recent=True).search(client, "imaging"))
        self.assertEqual(len(articles), 2)
        self.assertEqual(articles[0].page_content, "A study. A cohort")
        self.assertEqual(
            articles[0].metadata,
            {
                "doi": "10.4321/example",
                "pmid": "2345",
                "title": "Imaging cohorts",
                "published": "2023-08-03",
                "source_id": "W123",
                "url": "https://openalex.org/W123",
                "source": "openalex",
                "editorial_status": "doaj_indexed",
            },
        )
        self.assertEqual(articles[1].metadata["editorial_status"], "journal_article")
        self.assertEqual(articles[1].metadata["published"], "2018")
        self.assertEqual(articles[1].page_content, second["title"])

    def test_optional_secret_only_in_header_and_retraction_takes_precedence(self):
        retriever = OpenAlexRetriever(api_key="mock-token")
        self.assertNotIn("mock-token", repr(retriever))
        self.assertNotIn("api_key", retriever.model_dump())
        work = {
            "id": "https://openalex.org/W12",
            "title": "An article",
            "indexed_in": ["doaj"],
            "is_retracted": True,
            "ids": {"pmid": "https://other.invalid/123"},
        }

        def respond(request):
            self.assertEqual(request.headers["Authorization"], "Bearer mock-token")
            self.assertNotIn("mock-token", str(request.url))
            self.assertNotIn("sort", request.url.params)
            return httpx.Response(200, json={"results": [{}, work]})

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            (doc,) = retriever.search(client, "imaging")
        self.assertEqual(doc.metadata["editorial_status"], "retracted")
        self.assertEqual(doc.metadata["pmid"], "")

    def test_compressed_abstract_cannot_expand_past_the_text_limit(self):
        work = {
            "id": "https://openalex.org/W123",
            "title": "Compressed abstract",
            "abstract_inverted_index": {"a" * 8000: list(range(2000))},
        }
        response = httpx.Response(200, json={"results": [work]})
        with httpx.Client(transport=httpx.MockTransport(lambda req: response)) as client:
            (doc,) = OpenAlexRetriever().search(client, "imaging")
        self.assertLessEqual(len(doc.page_content), 32000)


class CrossrefUpdateTests(unittest.TestCase):
    def test_reads_only_incoming_updates_and_merges_duplicate_assertions(self):
        original = "10.1234/target"
        notice = "10.1234/notice"
        first = {
            "DOI": notice,
            "type": "retraction",
            "source": "retraction-watch",
            "updated": {"date-time": "2021-12-15T00:00:00Z"},
        }
        data = {
            "DOI": original,
            "updated-by": [first, dict(first, source="publisher"), {"DOI": "10.1234/untyped"}],
            "update-to": [{"DOI": "10.1234/older", "type": "correction"}],
            "relation": {
                "is-replaced-by": [{"id": "10.1234/new", "id-type": "doi"}],
                "replaces": [{"id": "10.1234/past", "id-type": "doi"}],
            },
        }

        def respond(request):
            self.assertEqual(request.url.host, "api.crossref.org")
            self.assertEqual(request.url.path, "/works/" + original)
            return httpx.Response(200, json={"message": data})

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            docs = list(CrossrefUpdatesRetriever().search(client, "https://doi.org/10.1234/TARGET"))
        self.assertEqual(
            [doc.metadata["update_type"] for doc in docs], ["retraction", "update", "replacement"]
        )
        self.assertEqual(docs[0].metadata["update_sources"], ["retraction-watch", "publisher"])
        self.assertEqual(docs[0].metadata["original_doi"], original)
        self.assertEqual(docs[0].metadata["doi"], notice)
        self.assertEqual(docs[0].metadata["url"], "https://doi.org/" + notice)
        self.assertEqual(docs[0].metadata["published"], "2021-12-15")

    def test_absence_returns_no_notices_and_invalid_doi_causes_no_request(self):
        original = "10.1234/target"
        retriever = CrossrefUpdatesRetriever()
        for response in [
            httpx.Response(200, json={"message": {"DOI": original, "updated-by": None}}),
            httpx.Response(404),
        ]:
            with httpx.Client(transport=httpx.MockTransport(lambda req: response)) as client:
                self.assertEqual(list(retriever.search(client, original)), [])
        with httpx.Client(transport=httpx.MockTransport(lambda req: self.fail())) as client:
            with self.assertRaises(ValueError):
                list(retriever.search(client, "not a DOI"))

    def test_in_situ_correction_can_share_the_original_doi(self):
        original = "10.1234/target"
        record = {"DOI": original, "updated-by": [{"DOI": original, "type": "correction"}]}
        response = httpx.Response(200, json={"message": record})
        with httpx.Client(transport=httpx.MockTransport(lambda req: response)) as client:
            (doc,) = CrossrefUpdatesRetriever().search(client, original)
        self.assertEqual(doc.metadata["doi"], doc.metadata["original_doi"])
        self.assertEqual(doc.metadata["update_type"], "correction")

    def test_recent_limits_documents_after_sorting_and_preserves_partial_dates(self):
        def update(suffix, date):
            return {
                "DOI": "10.1234/" + suffix,
                "type": "correction",
                "updated": {"date-parts": [date]},
            }

        record = {
            "DOI": "10.1234/target",
            "updated-by": [update("older", [2020]), update("newer", [2021, 2])],
        }
        with httpx.Client(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"message": record}))
        ) as client:
            (doc,) = CrossrefUpdatesRetriever(recent=True, top_k=1).search(client, record["DOI"])
        self.assertEqual(doc.metadata["published"], "2021-02")
        self.assertEqual(doc.metadata["doi"], "10.1234/newer")

    def test_limit_cannot_hide_a_registered_retraction_behind_recent_corrections(self):
        record = {
            "DOI": "10.1234/target",
            "updated-by": [
                {
                    "DOI": "10.1234/correction",
                    "type": "correction",
                    "updated": {"date-parts": [[2023]]},
                },
                {
                    "DOI": "10.1234/retraction",
                    "type": "retraction",
                    "updated": {"date-parts": [[2020]]},
                },
            ],
        }
        with httpx.Client(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"message": record}))
        ) as client:
            (doc,) = CrossrefUpdatesRetriever(recent=True, top_k=1).search(client, record["DOI"])
        self.assertEqual(doc.metadata["update_type"], "retraction")
