import hashlib
import io
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
from kb_fixtures import start
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from starlette.testclient import TestClient

from workshop_ml import article_sources as sources
from workshop_ml import (
    knowledge,
    literature,
    pdf_library,
    pdf_text,
    terminology,
    vectors,
)
from workshop_ml import (
    literature_watch as watch,
)


def example_pdf():
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for words in ("Research imaging protocol", "Independent polyp segmentation validation cohort"):
        page = writer.add_blank_page(400, 100)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
        )
        content = DecodedStreamObject()
        content.set_data(f"BT /F1 9 Tf 4 25 Td ({words}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(content)
    stream = io.BytesIO()
    writer.write(stream)
    return stream.getvalue()


class ArticleSourceTests(unittest.TestCase):
    def test_acquisition_retries_the_next_verified_copy_and_bounds_egress(self):
        copies = [
            ("https://arxiv.org/closed", "cc-by", "https://arxiv.org/", "10.1234/one"),
            ("https://zenodo.org/copy.pdf", "cc0", "https://zenodo.org/", "10.1234/one"),
        ]

        def attempts(req):
            return (
                httpx.Response(503)
                if req.url.host == "arxiv.org"
                else httpx.Response(200, content=example_pdf())
            )

        with httpx.Client(transport=httpx.MockTransport(attempts)) as client:
            with patch.object(sources, "locations", return_value=copies):
                self.assertEqual(sources.acquire(client, "id", "v1", "")[1], copies[1][0])
            with (
                patch.object(sources, "locations", return_value=copies[:1]),
                self.assertRaises(httpx.HTTPStatusError),
            ):
                sources.acquire(client, "id", "v1", "")
            with patch.object(sources, "locations", return_value=[]):
                self.assertIsNone(sources.acquire(client, "id", "v1", ""))
        with httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(403))) as client:
            self.assertIsNone(sources.download(client, copies[0][0]))
        with httpx.Client(
            transport=httpx.MockTransport(
                lambda req: httpx.Response(302, headers={"Location": "/loop"})
            )
        ) as client:
            self.assertIsNone(sources.download(client, copies[0][0]))
        with httpx.Client(
            transport=httpx.MockTransport(lambda req: httpx.Response(200, content=b"abc"))
        ) as client:
            with self.assertRaises(ValueError):
                sources.body(client, copies[0][0], limit=2)
        with patch.dict(os.environ, {"UNPAYWALL_EMAIL": "library@example.test"}):
            for status, value in [(404, {}), (200, {"doi": "10.1234/another"})]:
                with httpx.Client(
                    transport=httpx.MockTransport(lambda req: httpx.Response(status, json=value))
                ) as client:
                    self.assertEqual(list(sources.doi_locations(client, "10.1234/one")), [])
        self.assertEqual(
            sources.allowed_license("https://creativecommons.org/publicdomain/zero/1.0/"), "cc0"
        )

    def test_optional_watch_obeys_the_offline_setting_and_filters_source_results(self):
        with (
            patch.dict(os.environ, {"LITERATURE_LIVE": "0"}),
            patch.object(watch, "discover") as scan,
        ):
            watch.main(["--topic", "polyp segmentation"])
            scan.assert_not_called()
        with self.assertRaises(ValueError):
            watch.discover(["private unknown topic"])
        with patch.object(watch, "cycle") as cycle:
            watch.main(["--topic", "polyp segmentation", "--limit", "1"])
            cycle.assert_called_once_with(["polyp segmentation"], 1)
        with (
            patch.object(watch, "cycle", side_effect=TimeoutError),
            self.assertRaises(TimeoutError),
        ):
            watch.main(["--topic", "medical imaging"])
        with patch.object(pdf_text, "MAX_TEXT", 5), self.assertRaises(ValueError):
            pdf_text.passages(example_pdf())
        with patch.object(pdf_text, "MAX_PAGES", 1), self.assertRaises(ValueError):
            pdf_text.passages(example_pdf())

    def test_exact_pmc_metadata_and_license_lead_to_real_pdf_bytes(self):
        raw = example_pdf()

        def publisher(req):
            if req.url.path.endswith("esummary.fcgi"):
                return httpx.Response(
                    200,
                    json={
                        "result": {
                            "12": {
                                "articleids": [
                                    {"idtype": "pmc", "value": "PMC41"},
                                    {"idtype": "doi", "value": "10.1234/one"},
                                ]
                            }
                        }
                    },
                )
            if req.url.path == "/":
                return httpx.Response(
                    200,
                    text="<ListBucketResult><Contents><Key>metadata/PMC41.2.json</Key></Contents></ListBucketResult>",
                )
            if req.url.path.endswith(".json"):
                return httpx.Response(
                    200,
                    json={
                        "pmcid": "PMC41",
                        "pmid": 12,
                        "license_code": "CC BY",
                        "pdf_url": "s3://pmc-oa-opendata/PMC41.2/PMC41.2.pdf?md5=test",
                    },
                )
            return httpx.Response(200, content=raw)

        with httpx.Client(transport=httpx.MockTransport(publisher)) as api:
            result = sources.acquire(api, "pmid:12", "2026", "")
            self.assertEqual(
                result,
                (
                    raw,
                    sources.PMC + "/PMC41.2/PMC41.2.pdf",
                    "cc-by",
                    sources.PMC + "/metadata/PMC41.2.json",
                    "10.1234/one",
                ),
            )
        self.assertEqual(
            pdf_text.passages(raw)[1], (2, 0, "Independent polyp segmentation validation cohort")
        )

    def test_versioned_arxiv_and_doi_fallback_rejects_unlicensed_or_untrusted_locations(self):
        raw = example_pdf()
        oai = "<OAI-PMH><GetRecord><record><metadata><arXivRaw><id>1807.10165</id><version version='v1'/><doi>10.1234/study</doi><license>{}</license></arXivRaw></metadata></record></GetRecord></OAI-PMH>"
        hosts = []
        license_url = "https://creativecommons.org/licenses/by/4.0/"

        def server(req):
            hosts.append(req.url.host)
            if req.url.host == "oaipmh.arxiv.org":
                return httpx.Response(200, text=oai.format(license_url))
            if req.url.host == "api.unpaywall.org":
                return httpx.Response(
                    200,
                    json={
                        "doi": "10.1234/study",
                        "oa_locations": [
                            {"url_for_pdf": "https://zenodo.org/closed", "license": "unknown"},
                            {"url_for_pdf": "https://127.0.0.1/secret", "license": "cc-by"},
                            {"url_for_pdf": "https://zenodo.org/redirect", "license": "cc-by"},
                            {"url_for_pdf": "https://zenodo.org/paper.pdf", "license": "cc-by"},
                        ],
                    },
                )
            if req.url.path == "/redirect":
                return httpx.Response(302, headers={"Location": "http://127.0.0.1/"})
            if req.url.path == "/closed":
                self.fail("unlicensed location was contacted")
            return httpx.Response(200, content=raw)

        with (
            patch.dict(os.environ, {"UNPAYWALL_EMAIL": "library@example.test"}),
            httpx.Client(transport=httpx.MockTransport(server)) as api,
        ):
            rec = sources.acquire(api, "1807.10165", "v1", "")
            self.assertEqual(rec[1], "https://arxiv.org/pdf/1807.10165v1")
            license_url = "http://arxiv.org/licenses/nonexclusive-distrib/1.0/"
            rec = sources.acquire(api, "1807.10165", "v1", "")
            self.assertEqual(rec[1], "https://zenodo.org/paper.pdf")
            self.assertNotIn("127.0.0.1", hosts)
            self.assertEqual(list(sources.doi_locations(api, "invalid")), [])
            with self.assertRaises(ValueError):
                list(sources.locations(api, "garbage", "", ""))
        with httpx.Client(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, text="login"))
        ) as api:
            self.assertIsNone(sources.download(api, "https://arxiv.org/pdf/test"))
            self.assertIsNone(sources.download(api, "https://user@arxiv.org/test"))


@unittest.skipUnless(
    os.getenv("LITERATURE_OBJECT_ENDPOINT"), "requires the literature RustFS service"
)
class ThreeAgentIntegrationTests(unittest.TestCase):
    def test_watch_fetch_index_search_and_download_across_retries(self):
        collection = start()
        pid = "pmid:999999991"
        bucket = "test-literature-" + uuid4().hex
        self.enterContext(patch.dict(os.environ, {"LITERATURE_OBJECT_BUCKET": bucket}))
        raw = example_pdf()
        sha = hashlib.sha256(raw).hexdigest()

        def cleanup():
            store = pdf_library.storage()
            store.delete_object(Bucket=bucket, Key=f"pdf/{sha}.pdf")
            store.delete_bucket(Bucket=bucket)
            with terminology.connect() as db:
                db.execute("DELETE FROM kb.literature_watch WHERE pid=%s", (pid,))
            with vectors.client() as api:
                api.delete(f"/collections/{collection}_pdfs")

        notice = {"id": pid, "title": "Polyp segmentation study", "published": "2026-01-01"}
        with patch.object(literature, "citations", side_effect=[[], [notice], [], [notice]]):
            self.assertEqual(watch.discover(["polyp segmentation"]), 1)
            watch.discover(["polyp segmentation"])
        with terminology.connect() as db, httpx.Client() as client:
            with patch.object(sources, "acquire", return_value=None):
                self.assertTrue(watch.fetch_one(db, client))
                self.assertFalse(watch.fetch_one(db, client))
            self.assertEqual(
                db.execute(
                    "SELECT status FROM kb.literature_watch WHERE pid=%s", (pid,)
                ).fetchone()[0],
                "unavailable",
            )
            db.execute("UPDATE kb.literature_watch SET next_attempt=now() WHERE pid=%s", (pid,))
            with patch.object(
                sources,
                "acquire",
                return_value=(
                    raw,
                    "https://arxiv.org/pdf/1807.10165v1",
                    "cc-by",
                    "https://arxiv.org",
                    "10.1234/study",
                ),
            ):
                self.assertTrue(watch.fetch_one(db, client))
                self.addCleanup(cleanup)
            with patch.object(pdf_library, "load_pdf", side_effect=TimeoutError):
                self.assertTrue(watch.index_one(db))
                self.assertEqual(
                    db.execute(
                        "SELECT status,last_error FROM kb.literature_watch WHERE pid=%s", (pid,)
                    ).fetchone(),
                    ("stored", "TimeoutError"),
                )
            db.execute("UPDATE kb.literature_watch SET next_attempt=now() WHERE pid=%s", (pid,))
            self.assertTrue(watch.index_one(db))
            self.assertFalse(watch.index_one(db))
            self.assertEqual(
                db.execute("SELECT count(*) FROM kb.pdf_passage WHERE pid=%s", (pid,)).fetchone()[
                    0
                ],
                2,
            )
        with TestClient(knowledge.app) as api:
            result = api.post(
                "/recommend",
                json={
                    "q": "Independent polyp segmentation validation cohort",
                    "annotations": "masks",
                },
            ).json()
            page = next(hit for hit in result["article_passages"] if hit["page"] == 2)
            self.assertEqual(page["sha256"], sha)
            self.assertIn("Independent polyp", page["passage"])
            self.assertNotIn(pid, str(result["advice"]["candidates"]))
            self.assertEqual(api.get(f"/articles/{sha}.pdf").content, raw)
            for digest in ("x", "0" * 64):
                self.assertEqual(api.get(f"/articles/{digest}.pdf").status_code, 404)
