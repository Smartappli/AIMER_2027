import unittest

import httpx

from langchain_scientific_literature.doaj import DOAJRetriever
from langchain_scientific_literature.europepmc import EuropePMCRetriever


class EuropePMCRetrieverTests(unittest.TestCase):
    def test_journal_types_and_relevance_order(self):
        article = {
            "id": "35840566",
            "source": "MED",
            "title": "The Medical Segmentation Decathlon",
            "doi": "10.1038/s41467-022-30695-9",
            "abstractText": "<p>Public benchmark.</p>",
            "firstPublicationDate": "2022-07-15",
            "pubTypeList": {"pubType": ["Journal Article", "Comparative Study"]},
        }

        def respond(request):
            self.assertEqual(request.url.host, "www.ebi.ac.uk")
            self.assertIn(
                '(polyp OR segmentation) AND (SRC:MED OR SRC:PMC)', request.url.params["query"]
            )
            self.assertIn('PUB_TYPE:"preprint"', request.url.params["query"])
            self.assertNotIn("sort", request.url.params)
            self.assertEqual(request.url.params["pageSize"], "5")
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            article,
                            {
                                **article,
                                "pubTypeList": {"pubType": ["Journal Article", "Editorial"]},
                            },
                            {**article, "source": "PPR"},
                            {**article, "pubTypeList": {"pubType": ["Preprint"]}},
                            {**article, "source": "PMC", "id": "PMC/unsafe"},
                        ]
                    }
                },
            )

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            (doc,) = EuropePMCRetriever(top_k=5).search(client, "polyp OR segmentation")
        self.assertEqual(doc.page_content, "Public benchmark.")
        self.assertEqual(
            doc.metadata,
            {
                "source": "europepmc",
                "source_id": "35840566",
                "pmid": "35840566",
                "title": article["title"],
                "published": "2022-07-15",
                "doi": article["doi"],
                "url": "https://europepmc.org/article/MED/35840566",
                "editorial_status": "journal_article",
            },
        )

    def test_pmc_record_without_doi_or_abstract(self):
        def respond(request):
            self.assertEqual(request.url.params["sort"], "P_PDATE_D desc")
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "id": "PMC1234",
                                "source": "PMC",
                                "pubTypeList": {"pubType": ["Journal Article"]},
                                "title": "Public benchmark",
                                "pubYear": "2023",
                            }
                        ]
                    }
                },
            )

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            (doc,) = EuropePMCRetriever(recent=True).search(client, "segmentation")
        self.assertEqual(doc.page_content, doc.metadata["title"])
        self.assertEqual(doc.metadata["url"], "https://europepmc.org/articles/PMC1234")
        self.assertEqual(doc.metadata["published"], "2023")
        self.assertEqual((doc.metadata["pmid"], doc.metadata["doi"]), ("", ""))


class DOAJRetrieverTests(unittest.TestCase):
    def test_bibjson_metadata_and_safe_query_path(self):
        article_id = "0123456789abcdef0123456789abcdef"

        def respond(request):
            self.assertEqual(request.url.host, "doaj.org")
            self.assertIn(b"CT%2FMRI%20%26%20segmentation", request.url.raw_path)
            self.assertEqual(request.url.params["sort"], "index.date:desc")
            self.assertEqual(request.url.params["pageSize"], "3")
            article = {
                "id": article_id,
                "bibjson": {
                    "title": "CT and MRI",
                    "year": "2024",
                    "month": "3",
                    "abstract": "Imaging overview",
                    "identifier": [
                        {"type": "issn", "id": "0000-0000"},
                        {"type": "DOI", "id": "https://doi.org/10.1234/scan"},
                    ],
                },
            }
            return httpx.Response(
                200,
                json={
                    "results": [
                        {**article, "id": "../unknown"},
                        article,
                        {"id": "f" * 32, "bibjson": {}},
                    ]
                },
            )

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            (doc,) = DOAJRetriever(recent=True, top_k=3).search(client, "CT/MRI & segmentation")
        self.assertEqual(doc.page_content, "Imaging overview")
        self.assertEqual(
            doc.metadata,
            {
                "source": "doaj",
                "source_id": article_id,
                "title": "CT and MRI",
                "published": "2024-03",
                "doi": "10.1234/scan",
                "pmid": "",
                "url": f"https://doaj.org/article/{article_id}",
                "editorial_status": "doaj_indexed",
            },
        )

    def test_partial_record_and_limit(self):
        def respond(request):
            self.assertNotIn("sort", request.url.params)
            record = {"id": "f" * 32, "bibjson": {"title": "Research note", "month": "15"}}
            return httpx.Response(200, json={"results": [record, record]})

        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            (doc,) = DOAJRetriever(top_k=1).search(client, "research")
        self.assertEqual(doc.page_content, "Research note")
        self.assertEqual((doc.metadata["published"], doc.metadata["doi"]), ("", ""))
