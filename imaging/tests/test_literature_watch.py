import hashlib
import io
import json
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
from kb_fixtures import database, start
from langchain_core.documents import Document
from psycopg.types.json import Jsonb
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


def example_pdf(*pages):
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for words in pages or (
        "Research imaging protocol",
        "Independent polyp segmentation validation cohort",
    ):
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


def pmc_response(req, raw):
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


class ArticleSourceTests(unittest.TestCase):
    def test_doi_only_papers_require_matching_metadata_and_a_reusable_location(self):
        doi = "10.1234/paper#1"
        requested = []

        def publisher(req):
            requested.append(req.url.host)
            return httpx.Response(
                200,
                json={
                    "doi": doi,
                    "oa_locations": [
                        {"license": "cc-by", "url_for_pdf": "https://zenodo.org/copy.pdf"}
                    ],
                },
            )

        with (
            patch.dict(os.environ, {"UNPAYWALL_EMAIL": "library@example.test"}),
            httpx.Client(transport=httpx.MockTransport(publisher)) as api,
        ):
            result = list(sources.locations(api, "https://doi.org/10.1234/paper%231", "", doi))
            self.assertEqual(result[0][:2], ("https://zenodo.org/copy.pdf", "cc-by"))
            with self.assertRaises(ValueError):
                list(sources.locations(api, "https://doi.org/10.1234/other", "", doi))
            self.assertEqual(requested, ["api.unpaywall.org"])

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
        with patch.object(watch, "cycle") as cycle:
            watch.main(["--catalog-only", "--limit", "1"])
            cycle.assert_called_once_with([], 1)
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
        with httpx.Client(transport=httpx.MockTransport(lambda req: pmc_response(req, raw))) as api:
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
            self.assertIsNone(sources.acquire(api, "1807.10165", "v1", "10.1234/study"))
            self.assertNotIn("api.unpaywall.org", hosts)
            rec = sources.acquire(api, "https://doi.org/10.1234/study", "", "10.1234/study")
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

    def test_latest_pmc_version_is_numeric_and_retraction_stops_all_fallbacks(self):
        hits = []
        retracted = False

        def publisher(req):
            hits.append(req.url.path)
            if req.url.path.endswith("esummary.fcgi"):
                return httpx.Response(
                    200,
                    json={
                        "result": {
                            "12": {
                                "articleids": [
                                    {"idtype": "pmc", "value": "PMC41"},
                                    {"idtype": "doi", "value": "10.1234/p"},
                                ]
                            }
                        }
                    },
                )
            if req.url.path == "/":
                more = "continuation-token" not in req.url.params
                version = 9 if more else 10
                marker = (
                    "<IsTruncated>true</IsTruncated><NextContinuationToken>after9</NextContinuationToken>"
                    if more
                    else ""
                )
                return httpx.Response(
                    200,
                    text=f"<ListBucketResult>{marker}<Contents><Key>metadata/PMC41.{version}.json</Key></Contents></ListBucketResult>",
                )
            if req.url.path == "/metadata/PMC41.10.json":
                return httpx.Response(
                    200,
                    json={
                        "pmcid": "PMC41",
                        "pmid": 12,
                        "license_code": "CC BY",
                        "is_retracted": retracted,
                        "pdf_url": "s3://pmc-oa-opendata/PMC41.10/PMC41.10.pdf",
                    },
                )
            self.fail(f"Unexpected URL {req.url}")

        with (
            patch.dict(os.environ, {"UNPAYWALL_EMAIL": "library@example.test"}),
            httpx.Client(transport=httpx.MockTransport(publisher)) as api,
        ):
            latest = next(sources.locations(api, "pmid:12", "", ""))
            self.assertEqual(
                latest[:3],
                (
                    sources.PMC + "/PMC41.10/PMC41.10.pdf",
                    "cc-by",
                    sources.PMC + "/metadata/PMC41.10.json",
                ),
            )
            retracted = True
            self.assertEqual(list(sources.locations(api, "pmid:12", "", "")), [])
        self.assertEqual(hits.count("/metadata/PMC41.10.json"), 2)


@unittest.skipUnless(
    os.getenv("PGHOST") or os.getenv("KNOWLEDGE_DATABASE_URL"), "requires PostgreSQL"
)
class PublicationUpdateTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(database())
        self.db = self.enterContext(terminology.connect())
        terminology.begin_update(self.db)

    def test_catalogue_seeds_identifiers_once_preserving_revision_and_retry_state(self):
        db = self.db
        card = watch.evidence.approved_cards()[
            "smp", "unetplusplus", "1807.10165", "asu-mayo-polyps"
        ]
        rows = [
            ("pmid:12", {}),
            (card["publication_id"], {}),
            ("2101.12345", {"version": "v2"}),
            ("2101.54321", {}),
            ("https://doi.org/10.1234/Article", {}),
            ("https://not-a-publisher.example/paper", {}),
        ]
        with db.cursor() as cur:
            cur.executemany(
                """INSERT INTO kb.paper(pid,point,title,url,metadata,terms)
                   VALUES (%s,%s,'Published medical study','','{}'::jsonb || %s,''::tsvector)""",
                [(pid, uuid4(), Jsonb(metadata)) for pid, metadata in rows],
            )
        watch.seed_catalog(db, ("pubmed",))
        self.assertEqual(
            db.execute("SELECT pid FROM kb.literature_watch ORDER BY pid").fetchall(),
            [("https://doi.org/10.1234/article",), ("pmid:12",)],
        )
        watch.seed_catalog(db, ("pubmed", "arxiv"))
        with patch.object(sources, "acquire", return_value=None) as acquire:
            self.assertTrue(watch.fetch_one(db, None))
            acquire.assert_called_once_with(None, "pmid:12", "", "")
        watch.queue_revision(db, "2101.12345", "v4")
        watch.seed_catalog(db, ("pubmed", "arxiv"))
        self.assertEqual(
            db.execute(
                "SELECT pid,revision,status FROM kb.literature_watch ORDER BY pid"
            ).fetchall(),
            [
                (card["publication_id"], card["version"], "queued"),
                ("2101.12345", "v4", "queued"),
                ("2101.54321", "", "queued"),
                ("https://doi.org/10.1234/article", "", "queued"),
                ("pmid:12", "", "unavailable"),
            ],
        )

    def test_crossref_rotation_archives_notices_and_filters_both_search_paths(self):
        db = self.db
        dois = ["10.1234/error", "10.1234/fixed", "10.1234/withdrawn"]
        points = []
        for doi in dois:
            pid = "https://doi.org/" + doi
            paper = {"id": pid, "title": "Imaging study", "doi": doi, "published": "2026"}
            self.assertTrue(watch.remember(db, "doaj", paper))
            db.execute("UPDATE kb.literature_watch SET status='indexed' WHERE pid=%s", (pid,))
            db.execute("INSERT INTO kb.literature_doi_check(doi) VALUES (%s)", (doi,))
            point = uuid4()
            points.append(str(point))
            db.execute(
                "INSERT INTO kb.pdf_passage(pid,page,chunk,point,passage) VALUES (%s,1,0,%s,'study')",
                (pid, point),
            )
        db.execute(
            "INSERT INTO kb.catalog(fingerprint,collection,projection) VALUES ('f','test','')"
        )
        db.execute("UPDATE kb.literature_watch SET pdf_url='https://zenodo.org/paper.pdf'")

        def notices(doi):
            if doi == dois[0]:
                raise TimeoutError
            kind = "correction" if doi == dois[1] else "retraction"
            return [
                Document(
                    page_content=kind,
                    metadata={"original_doi": doi, "doi": doi + ".notice", "update_type": kind},
                )
            ]

        with patch.object(watch.CrossrefUpdatesRetriever, "invoke", side_effect=notices) as lookup:
            self.assertTrue(all(watch.check_doi(db) for _ in dois))
            self.assertFalse(watch.check_doi(db))
            self.assertEqual([call.args[0] for call in lookup.call_args_list], dois)
        self.assertEqual(
            db.execute(
                "SELECT last_error FROM kb.literature_doi_check WHERE doi=%s", (dois[0],)
            ).fetchone(),
            ("TimeoutError",),
        )
        db.execute("UPDATE kb.literature_doi_check SET next_check=now()")
        with patch.object(watch.CrossrefUpdatesRetriever, "invoke", return_value=[]):
            self.assertTrue(all(watch.check_doi(db) for _ in dois))
        self.assertEqual(db.execute("SELECT count(*) FROM kb.literature_notice").fetchone()[0], 2)
        with (
            patch.object(vectors, "client"),
            patch.object(vectors, "nearest", return_value=points[::-1]),
            patch.object(pdf_library.retrieval, "projection"),
        ):
            hits = pdf_library.search(db, "study")
        self.assertCountEqual(
            [row["id"] for row in hits], ["https://doi.org/" + doi for doi in dois[:2]]
        )

    def test_exact_arxiv_lookup_advances_versions_and_discovery_cannot_regress_them(self):
        db = self.db
        paper = {"id": "1807.10165", "title": "Imaging study", "revision": "v2"}
        self.assertTrue(watch.remember(db, "arxiv", paper))
        db.execute(
            "UPDATE kb.literature_watch SET status='indexed',sha256='v2-digest',pdf_url='v2.pdf'"
        )
        record = {"version": [{"@version": "v10"}, {"@version": "v2"}]}
        with patch.object(sources, "arxiv_record", return_value=record):
            self.assertTrue(watch.check_arxiv(db, None))
            self.assertFalse(watch.check_arxiv(db, None))
        watch.remember(db, "arxiv", paper)
        self.assertEqual(
            db.execute(
                "SELECT revision,status,doi,sha256,pdf_url FROM kb.literature_watch"
            ).fetchone(),
            ("v10", "queued", "", None, None),
        )
        for pid, doi in [
            ("https://openalex.org/W123", ""),
            ("https://doi.org/10.1234/one", "10.1234/two"),
        ]:
            self.assertFalse(
                watch.remember(db, "openalex", {"id": pid, "doi": doi, "title": "Imaging study"})
            )

    def test_openalex_retraction_excludes_an_existing_pmid_with_the_same_doi(self):
        db = self.db
        doi = "10.1234/withdrawn"
        paper = {"id": "pmid:27", "doi": doi, "title": "Imaging study"}
        self.assertTrue(watch.remember(db, "europepmc", paper))
        notice = {**paper, "id": "https://doi.org/" + doi, "editorial_status": "retracted"}
        self.assertFalse(watch.remember(db, "openalex", notice))
        self.assertFalse(watch.fetch_one(db, None))
        self.assertEqual(
            db.execute("SELECT pid FROM kb.literature_watch").fetchall(), [("pmid:27",)]
        )
        db.execute("UPDATE kb.literature_watch SET status='indexed'")
        self.assertFalse(db.execute("SELECT pid FROM kb.indexed_literature").fetchall())

    def test_superseded_stored_version_keeps_provenance_without_becoming_public(self):
        db = self.db
        pid = "1807.10165"
        paper = {"id": pid, "title": "Imaging study", "revision": "v1"}
        digest = hashlib.sha256(b"first").hexdigest()
        url, source = f"https://arxiv.org/pdf/{pid}v1", f"https://arxiv.org/abs/{pid}v1"
        watch.remember(db, "arxiv", paper)
        with (
            patch.object(sources, "acquire", return_value=(b"first", url, "cc-by", source, "")),
            patch.object(pdf_library, "store_pdf", return_value=digest),
        ):
            self.assertTrue(watch.fetch_one(db, None))
        watch.remember(db, "arxiv", {**paper, "revision": "v2"})
        db.commit()
        self.assertEqual(
            db.execute(
                "SELECT revision,sha256,pdf_url,license,license_source,published FROM kb.literature_pdf_version"
            ).fetchone(),
            ("v1", digest, url, "cc-by", source, False),
        )
        self.assertEqual(
            db.execute("SELECT revision,status,sha256 FROM kb.literature_watch").fetchone(),
            ("v2", "queued", None),
        )
        with patch.object(pdf_library, "load_pdf") as load:
            self.assertIsNone(pdf_library.published_pdf(digest))
            load.assert_not_called()

    def test_published_digest_survives_replacement_and_publisher_copies_have_no_arxiv_revision(
        self,
    ):
        db = self.db
        pid, doi = "1807.10165", "10.1234/study"
        paper = {"id": pid, "title": "Imaging study", "revision": "v2", "doi": doi}
        prior = hashlib.sha256(b"version two").hexdigest()
        newer = hashlib.sha256(b"publisher copy").hexdigest()
        source = f"https://arxiv.org/abs/{pid}v2"
        watch.remember(db, "arxiv", paper)
        db.execute(
            """UPDATE kb.literature_watch SET status='indexed',sha256=%s,pdf_url=%s,
                      license_source=%s,license='cc-by'""",
            (prior, f"https://arxiv.org/pdf/{pid}v2", source),
        )
        terminology.begin_update(db)  # Simulate upgrading an existing deployment.
        watch.remember(db, "arxiv", {**paper, "revision": "v3"})
        with patch.object(sources, "acquire", return_value=None):
            self.assertTrue(watch.fetch_one(db, None))
        self.assertEqual(
            db.execute(
                "SELECT status,sha256 FROM kb.literature_watch WHERE pid=%s", (pid,)
            ).fetchone(),
            ("unavailable", None),
        )
        self.assertFalse(db.execute("SELECT pid FROM kb.indexed_literature").fetchall())
        doi_pid = "https://doi.org/" + doi
        with (
            patch.object(
                sources,
                "acquire",
                return_value=(
                    b"publisher copy",
                    "https://zenodo.org/copy.pdf",
                    "cc0",
                    "https://api.unpaywall.org/v2/" + doi,
                    doi,
                ),
            ),
            patch.object(pdf_library, "store_pdf", return_value=newer),
        ):
            self.assertTrue(watch.fetch_one(db, None))
        with (
            patch.object(pdf_library, "load_pdf"),
            patch.object(pdf_library.subprocess, "run") as parse,
            patch.object(pdf_library, "store_passages"),
        ):
            parse.return_value.stdout = b'{"scans":[],"passages":[]}'
            pdf_library.index(db, doi_pid, newer, "test")
        db.commit()
        with patch.object(
            pdf_library,
            "load_pdf",
            side_effect=lambda digest: {prior: b"version two", newer: b"publisher copy"}[digest],
        ):
            self.assertEqual(pdf_library.published_pdf(prior), b"version two")
            self.assertEqual(pdf_library.published_pdf(newer), b"publisher copy")
            self.assertIsNone(pdf_library.published_pdf("0" * 64))
        self.assertCountEqual(
            db.execute("SELECT pid,revision,sha256 FROM kb.literature_pdf_version").fetchall(),
            [(pid, "v2", prior), (doi_pid, "", newer)],
        )


@unittest.skipUnless(
    os.getenv("LITERATURE_OBJECT_ENDPOINT"), "requires the literature RustFS service"
)
class ThreeAgentIntegrationTests(unittest.TestCase):
    def test_catalogue_cycle_indexes_a_licensed_pmc_edition_once(self):
        self.enterContext(database())
        bucket = "test-catalogue-" + uuid4().hex
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "LITERATURE_LIVE": "1",
                    "LITERATURE_SOURCES": "pubmed",
                    "LITERATURE_OBJECT_BUCKET": bucket,
                },
            )
        )
        pid = "pmid:12"
        collection = pdf_library.retrieval.publish(
            {
                pid: {
                    "title": "Polyp segmentation study",
                    "url": "https://pubmed.ncbi.nlm.nih.gov/12/",
                }
            },
            [],
        )
        raw = example_pdf()
        digest = hashlib.sha256(raw).hexdigest()

        def cleanup():
            with vectors.client() as api:
                api.delete(f"/collections/{collection}_pdfs")
                api.delete(f"/collections/{collection}")
            store = pdf_library.storage()
            store.delete_object(Bucket=bucket, Key=f"pdf/{digest}.pdf")
            store.delete_bucket(Bucket=bucket)

        pdf_library.storage().create_bucket(Bucket=bucket)
        self.addCleanup(cleanup)
        requests = []

        def publisher(req):
            requests.append(req.url.path)
            return pmc_response(req, raw)

        acquire = sources.acquire
        with (
            httpx.Client(transport=httpx.MockTransport(publisher)) as api,
            patch.object(sources, "acquire", side_effect=lambda _, *args: acquire(api, *args)),
            patch.object(watch, "discover") as discover,
        ):
            watch.main(["--catalog-only", "--limit", "1"])
            watch.main(["--catalog-only", "--limit", "1"])
            discover.assert_not_called()
        self.assertEqual(requests.count("/PMC41.2/PMC41.2.pdf"), 1)
        with terminology.connect() as db:
            self.assertEqual(
                db.execute(
                    "SELECT pid,sha256,license,license_source,published FROM kb.literature_pdf_version"
                ).fetchall(),
                [(pid, digest, "cc-by", sources.PMC + "/metadata/PMC41.2.json", True)],
            )
            hits = pdf_library.search(db, "Independent polyp segmentation")
            self.assertIn(
                (pid, 2, digest), [(hit["id"], hit["page"], hit["sha256"]) for hit in hits]
            )
        self.assertEqual(pdf_library.published_pdf(digest), raw)

    def test_watch_fetch_index_search_and_download_across_retries(self):
        collection = start()
        pid = "pmid:999999991"
        bucket = "test-literature-" + uuid4().hex
        self.enterContext(patch.dict(os.environ, {"LITERATURE_OBJECT_BUCKET": bucket}))
        finding = "The study validated polyp segmentation in an independent cohort."
        reference_title = "The model reduced errors in polyp segmentation."
        raw = example_pdf("Research imaging protocol", finding + " References", reference_title)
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
                3,
            )

        async def generate(payload, *, read_timeout):
            if "verdict" in payload["format"]["properties"]:
                return {"language": "fr", "verdict": "entailed"}, 0
            if "statements" not in payload["format"]["properties"]:
                return {"recommendations": []}, 0
            sources = json.loads(payload["prompt"])["excerpts"]
            self.assertNotIn(reference_title, [row["text"] for row in sources])
            ref = next(row["id"] for row in sources if row["text"] == finding)
            return {
                "statements": [
                    {
                        "text": "L’étude a validé la segmentation des polypes dans une cohorte indépendante.",
                        "sources": [{"id": ref, "support": finding}],
                    }
                ]
            }, 0

        with (
            patch.dict(
                os.environ,
                {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test", "OLLAMA_PRELOAD": "0"},
            ),
            patch.object(knowledge.ollama, "generate", side_effect=generate),
            TestClient(knowledge.app) as api,
        ):
            result = api.post(
                "/recommend",
                json={
                    "lang": "fr",
                    "q": "Independent polyp segmentation validation cohort",
                    "annotations": "masks",
                },
            ).json()
            page = next(hit for hit in result["article_passages"] if hit["page"] == 2)
            self.assertEqual(page["sha256"], sha)
            self.assertIn(finding, page["passage"])
            reference = next(hit for hit in result["article_passages"] if hit["page"] == 3)
            self.assertEqual(reference["passage"], reference_title)
            self.assertTrue(reference["in_references"])
            self.assertEqual(result["pdf_synthesis"]["status"], "generated")
            (statement,) = result["pdf_synthesis"]["statements"]
            (citation,) = statement["citations"]
            self.assertEqual(
                (citation["title"], citation["page"], citation["version"]),
                (page["title"], 2, f"sha256:{sha}"),
            )
            self.assertEqual(citation["quote"], finding)
            self.assertNotIn(pid, str(result["advice"]["candidates"]))
            self.assertEqual(api.get(f"/articles/{citation['sha256']}.pdf").content, raw)
            for digest in ("x", "0" * 64):
                self.assertEqual(api.get(f"/articles/{digest}.pdf").status_code, 404)
