import asyncio
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import numpy as np
from kb_fixtures import CASES, dump, start, synthetic
from langchain_core.documents import Document
from starlette.testclient import TestClient

from benchmarks import retrieval as benchmark
from workshop_ml import catalog, graph, knowledge, literature, retrieval, terminology, vectors


class KnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.collection = start()
        synthetic()

    def test_graph_benchmark_and_citation_paths(self):
        cases = json.loads(benchmark.REFERENCE.read_text()) + CASES
        with terminology.connect() as db:
            report = benchmark.evaluate(db, cases)
            for case, relation in zip(CASES, ("mention", "ancestor of", "Maps to"), strict=True):
                hit = retrieval.retrieve(db, "segmentation", case["query"])[0]
                self.assertEqual(hit["model"], "unet")
                ref = hit["references"][0]
                self.assertEqual(ref["id"], "1505.04597")
                self.assertEqual(ref["concept_path"]["relation"], relation)
                self.assertEqual(ref["concept_path"]["snomed_code"], "DEMO-B")
            self.assertFalse(graph.paths(db, "ancien terme inactif")[0])
            self.assertFalse(retrieval.retrieve(db, "count", CASES[0]["query"]))
        modes = report["modes"]
        self.assertGreater(modes["graph"]["recall_at_k"], modes["hybrid"]["recall_at_k"])
        self.assertEqual(
            modes["graph"]["cases"][:5],
            [
                {**old, "ms": new["ms"]}
                for old, new in zip(
                    modes["hybrid"]["cases"][:5], modes["graph"]["cases"][:5], strict=True
                )
            ],
        )
        benchmark.save(report, Path("reports/retrieval/run.json"))

    def test_neo4j_publication_and_degraded_search(self):
        edition = graph.synchronize()
        self.assertTrue(edition)
        with graph.client() as api:
            manifest = graph.cypher(
                api,
                "MATCH (v:AimerEdition {key:$id}) RETURN v.CITES,v.MENTIONS,v.HAS_CHILD,v.MAPS_TO",
                id=edition,
            )
            self.assertTrue(all(n > 0 for n in manifest[0]))
        query = CASES[1]["query"]
        with terminology.connect() as db:
            with patch.object(graph, "cypher", return_value=[]):
                self.assertEqual(graph.paths(db, query), ({}, "pending"))
            db.execute("UPDATE kb.graph_release SET format=0")
            self.assertEqual(graph.paths(db, query), ({}, "pending"))
            db.execute("DELETE FROM kb.vocabulary_release")
            self.assertEqual(graph.paths(db, query), ({}, "no_vocabulary"))
            db.rollback()
        with (
            patch.object(graph, "cypher", side_effect=graph.GraphError("test outage")),
            TestClient(knowledge.app) as api,
        ):
            data = api.get("/retrieve", params={"q": "neuronal structures"}).json()
            self.assertEqual(data["graph_status"], "unavailable")
            self.assertTrue(data["matches"])
        with (
            patch.object(graph, "current", return_value=False),
            patch.object(graph, "copy_edges", side_effect=graph.GraphError("interrupted")),
            self.assertRaises(graph.GraphError),
        ):
            graph.synchronize()
        self.assertEqual(graph.synchronize(), edition)

    def test_graph_error_responses_and_watcher_retry(self):
        fake = MagicMock()
        fake.post.return_value.json.return_value = {"errors": [{"code": "Neo.ClientError.Test"}]}
        with self.assertRaisesRegex(graph.GraphError, "Neo.ClientError.Test"):
            graph.cypher(fake, "RETURN 1")
        with (
            patch.object(graph, "synchronize", side_effect=httpx.ConnectError("unavailable")),
            patch.object(graph.time, "sleep", side_effect=InterruptedError),
            self.assertRaises(InterruptedError),
        ):
            graph.watch()

    def test_qdrant_outage_preserves_local_results_and_blocks_incomplete_comparisons(self):
        with (
            patch.object(vectors, "nearest", side_effect=httpx.ConnectError("offline")),
            TestClient(knowledge.app) as api,
        ):
            data = api.get("/retrieve", params={"q": CASES[1]["query"]}).json()
            self.assertEqual(
                (data["catalog_status"], data["vector_status"], data["graph_status"]),
                ("ok", "unavailable", "ready"),
            )
            self.assertTrue(
                any(
                    ref.get("concept_path")
                    for model in data["matches"]
                    for ref in model["references"]
                )
            )
            query = {"q": "neuronal structures", "goal": "segmentation"}
            self.assertEqual(api.post("/review-packet", json=query).status_code, 503)
            with patch.object(graph, "paths", return_value=({}, "unavailable")):
                data = api.post("/recommend", json=query).json()
                self.assertEqual(data["graph_status"], "unavailable")
                self.assertTrue(data["matches"])
            with terminology.connect() as db, self.assertRaises(httpx.ConnectError):
                retrieval.ranked_papers(db, query["q"], "hybrid")

    def test_import_rollback_and_repeatable_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with self.assertRaisesRegex(ValueError, "exactly one"):
                terminology.import_athena(directory)
            self.assertEqual(terminology.import_athena(dump(directory)), "synthetic-research-v1")
            with self.assertRaisesRegex(ValueError, "header"):
                terminology.import_athena(dump(directory, broken=True))
            dump(directory)
            (directory / "VOCABULARY.csv").write_text(
                "\t".join(terminology.TABLES["vocabulary"].split()) + "\n"
            )
            with self.assertRaisesRegex(ValueError, "SNOMED"):
                terminology.import_athena(directory)
        with terminology.connect() as db:
            self.assertIn("1505.04597", graph.paths(db, CASES[1]["query"])[0])
        self.assertEqual(catalog.build(), self.collection)
        with (
            patch.object(vectors, "index", side_effect=httpx.ConnectError("unavailable")),
            self.assertRaises(httpx.ConnectError),
        ):
            retrieval.publish(
                {"abc": {"title": "Public research", "url": "https://example.org/paper"}}, []
            )
        self.assertEqual(catalog.build(), self.collection)
        with vectors.client() as api:
            self.assertIsNone(vectors.size(api, "absent_collection"))
            points = api.post(
                f"/collections/{self.collection}/points/scroll",
                json={"limit": 2, "with_payload": True},
            ).json()["result"]["points"]
            self.assertTrue(all(not p.get("payload") for p in points))
        with terminology.connect() as db:
            db.execute("DELETE FROM kb.catalog")
            with self.assertRaises(retrieval.CatalogUnavailable):
                retrieval.ranked_papers(db, "unet")
            db.rollback()

    def test_inbox_accepts_a_stable_zip_and_requires_an_unambiguous_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pending = root / "incoming.zip"
            pending.write_bytes(b"partial")

            def finish(_):
                if pending.exists():
                    pending.unlink()
                    dump(root, archive=True)

            with patch.object(terminology.time, "sleep", side_effect=finish):
                complete = terminology.wait_for_zip(root)
            self.assertEqual(complete.name, "vocabulary.zip")
            pending.touch()
            with self.assertRaisesRegex(ValueError, "Multiple archives"):
                terminology.wait_for_zip(root)

    def test_vector_consistency_and_empty_query(self):
        model = vectors.Projection.fit(["magnet imaging", "magnet resonance", "test count"])
        self.assertTrue(
            np.allclose(
                model.vector("magnet"), vectors.Projection.load(model.dump()).vector("magnet")
            )
        )
        self.assertEqual(model.vector("qqqqqq"), [])
        self.assertEqual(vectors.nearest(None, "test", [], 3), [])
        with self.assertRaisesRegex(ValueError, "indexable"):
            vectors.Projection.fit(["a"])
        api = MagicMock()
        api.post.return_value.json.return_value = {"result": {"count": 0}}
        with self.assertRaisesRegex(RuntimeError, "Incomplete"):
            vectors.index(api, "test", model, [("id", "magnet")])


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start()

    def test_local_scope_keeps_catalogue_results_and_skips_literature_providers(self):
        body = {"model": "unet", "goal": "segmentation", "literature_scope": "local"}
        with (
            patch.dict(os.environ, {"LITERATURE_LIVE": "1"}),
            patch.object(knowledge.agents, "discovery_providers") as providers,
            patch.object(literature, "search_source") as search,
            TestClient(knowledge.app) as api,
        ):
            for extra in ({}, {"public_query": "medical image segmentation"}):
                with self.subTest(extra=extra):
                    response = api.post("/recommend", json={**body, **extra})
                    self.assertEqual(response.status_code, 200)
                    result = response.json()
                    self.assertEqual(result["catalog_status"], "ok")
                    self.assertTrue(any(row["model"] == "unet" for row in result["matches"]))
                    self.assertEqual(result["literature"], [])
            self.assertEqual(
                api.post("/recommend", json={**body, "literature_scope": "unknown"}).status_code,
                400,
            )
            providers.assert_not_called()
            search.assert_not_awaited()

    def test_three_concurrent_sources_and_no_unattributed_model_link(self):
        barrier = threading.Barrier(3, timeout=4)
        own_lookup = knowledge.lookup

        def local(desc):
            barrier.wait()
            return own_lookup(desc)

        def external(source, query):
            words = ("medical", "image", "segmentation")
            self.assertEqual(
                query,
                " AND ".join(
                    f'abs:"{w}"' if source == "arxiv" else f'"{w}"[Title/Abstract]' for w in words
                ),
            )
            barrier.wait()
            return {
                "source": source,
                "status": "ok",
                "publications": [{"id": "pmid:999", "title": "External study"}],
            }

        with (
            patch.dict(os.environ, {"LITERATURE_LIVE": "1"}),
            patch.object(knowledge, "lookup", side_effect=local),
            patch.object(literature, "guarded_search", side_effect=external),
            TestClient(knowledge.app) as api,
        ):
            data = api.get(
                "/recommend?goal=count&model=YOLO&public_query=medical+image+segmentation"
            ).json()
        self.assertEqual(data["catalog_status"], "ok")
        self.assertEqual([s["source"] for s in data["literature"]], ["arxiv", "pubmed"])
        self.assertNotIn("pmid:999", str(data["matches"]))
        with (
            patch.dict(os.environ, {"LITERATURE_LIVE": "1"}),
            patch.object(literature, "guarded_search", side_effect=ValueError),
            TestClient(knowledge.app) as api,
        ):
            self.assertEqual(
                api.get("/recommend?goal=count").json()["literature"][0]["status"], "unavailable"
            )
            self.assertEqual(api.get("/retrieve?q=local-only").json()["literature"], [])
        with (
            patch.object(knowledge, "lookup", side_effect=httpx.ConnectError("offline")),
            TestClient(knowledge.app) as api,
        ):
            self.assertEqual(api.get("/retrieve?q=test").status_code, 503)
            self.assertEqual(api.get("/recommend?goal=count").status_code, 503)
        with (
            patch.object(knowledge, "lookup", side_effect=ValueError("unexpected")),
            self.assertRaises(ValueError),
        ):
            asyncio.run(knowledge.retrieve_public({"goal": "all", "query": "x"}))

    def test_langchain_connectors_and_identifiers(self):
        docs = [
            Document(
                page_content="public",
                metadata={"Title": "A paper", "Entry ID": "https://arxiv.org/abs/1505.04597v3"},
            ),
            Document(page_content="unknown", metadata={"Entry ID": "https://example.org/1"}),
        ]
        with patch.object(literature.PublicArxiv, "invoke", return_value=docs):
            row = literature.citations("arxiv", "test", 1)[0]
            self.assertEqual(row["url"], "https://arxiv.org/abs/1505.04597")
        with (
            patch.object(
                literature.PublicArxiv,
                "invoke",
                return_value=[Document(page_content="Arxiv exception: test")],
            ),
            self.assertRaises(RuntimeError),
        ):
            literature.citations("arxiv", "test", 2)
        with patch.object(literature.arxiv_client(), "results", return_value=[]):
            self.assertFalse(literature.PublicArxiv().invoke("test"))
        article = "<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID Version='1'>123</PMID><Article><ArticleTitle>Example</ArticleTitle></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"

        def response(request):
            return (
                httpx.Response(200, json={"esearchresult": {"idlist": ["123", "bad"]}})
                if "esearch" in request.url.path
                else httpx.Response(200, text=article)
            )

        client = httpx.Client(transport=httpx.MockTransport(response))
        with patch.object(literature.httpx, "Client", return_value=client):
            self.assertEqual(literature.citations("pubmed", "test", 1)[0]["id"], "pmid:123")
        docs = [
            Document(page_content="", metadata={"uid": "invalid"}),
            Document(page_content="", metadata={"uid": "222"}),
        ]
        with patch.object(literature.PublicPubMed, "invoke", return_value=docs):
            self.assertEqual(literature.citations("pubmed", "other", 1), [])
        client = httpx.Client(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(200, json={"esearchresult": {"idlist": []}})
            )
        )
        with patch.object(literature.httpx, "Client", return_value=client):
            self.assertEqual(literature.PublicPubMed().invoke("zero"), [])
        with literature.LOCKS["pubmed"]:
            self.assertEqual(literature.guarded_search("pubmed", "public")["status"], "busy")
        with patch.object(literature, "citations", return_value=[]):
            self.assertEqual(literature.guarded_search("pubmed", "public")["status"], "ok")
