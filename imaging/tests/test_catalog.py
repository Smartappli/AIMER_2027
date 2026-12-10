import asyncio
import json
import os
import unittest
from unittest.mock import AsyncMock, Mock, patch

import httpx
from kb_fixtures import start
from starlette.testclient import TestClient

from workshop_ml import catalog, knowledge, terminology
from workshop_ml.retrieval import retrieve


class CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        start()
        cls.api = TestClient(knowledge.app)

    def test_complete_real_registries_and_scoped_scientific_evidence(self):
        with terminology.connect() as db:
            rows = dict(db.execute("SELECT library,count(*) FROM kb.model GROUP BY library"))
            self.assertGreater(rows["timm"], 3000)
            self.assertEqual(rows["smp"], len(catalog.smp.MODEL_ARCHITECTURES_MAPPING))
            self.assertEqual(rows["smp-encoder"], len(catalog.smp.encoders.get_encoder_names()))
            self.assertEqual(
                db.execute(
                    "SELECT count(*) FROM kb.model m WHERE NOT EXISTS (SELECT 1 FROM kb.citation c WHERE c.model_id=m.id)"
                ).fetchone()[0],
                0,
            )
            self.assertIn("ResNet", str(retrieve(db, "classification", "resnet18")))
            for name, reference in (
                ("emo_1m", "2301.01146"),
                ("emo2_1m", "2412.06674"),
                ("tinynext_t", "https://doi.org/10.1109/ICCV51701.2025.01852"),
            ):
                with self.subTest(model=name):
                    response = self.api.get(
                        "/recommend", params={"model": name, "goal": "classification"}
                    ).json()
                    result = next(row for row in response["matches"] if row["model"] == name)
                    self.assertIn(reference, [item["id"] for item in result["references"]])
            self.assertEqual(retrieve(db, "all", "?"), [])
            self.assertIn("ieeexplore", str(retrieve(db, "segmentation", "manet")))
            refs = retrieve(db, "classification", "csatv2")[0]["references"]
            self.assertTrue(all(r["relation"] == "related-method" for r in refs))
            self.assertTrue(
                all("arxiv.org/abs/" in str(row) for row in retrieve(db, "segmentation"))
            )

    def test_four_languages_free_search_and_absence_of_direct_evidence(self):
        with self.api:
            for lang, label in (
                ("en", "objects"),
                ("fr", "objets"),
                ("de", "Instanz"),
                ("nl", "object"),
            ):
                data = self.api.get(
                    "/recommend", params={"lang": lang, "goal": "count", "format": "slide"}
                ).json()
                self.assertIn(label, data["guidance"])
                self.assertEqual(data["matches"][0]["model"], "YOLO")
            self.assertTrue(self.api.get("/retrieve?q=unet").json()["matches"])
            self.assertEqual(self.api.get("/recommend?goal=invalid").status_code, 400)
            self.assertIn(
                "ne permettent", self.api.get("/recommend?model=unknownxyz").json()["guidance"]
            )
            self.assertEqual(
                self.api.get("/recommend?goal=segmentation&model=resnet18").json()["matches"][0][
                    "library"
                ],
                "smp-encoder",
            )
            self.assertIn(
                "ne permettent",
                self.api.get("/recommend?goal=classification&model=csatv2").json()["guidance"],
            )

    def test_optional_private_generator_ranking_and_failure(self):
        suggestions = [
            {"model_id": 99},
            {"model_id": 1, "reason": "Comparez les niveaux de résolution.", "paper_ids": [0, 999]},
            {"model_id": 0, "reason": "Sans source", "paper_ids": [999]},
        ]
        replies = Mock(
            side_effect=[
                httpx.Response(
                    200, json={"response": json.dumps({"recommendations": suggestions})}
                ),
                httpx.ConnectError("offline"),
                httpx.Response(200, content=b" " * (64 * 1024 + 1)),
                httpx.Response(200, json={"response": '{"recommendations": []}'}),
            ]
        )
        client = httpx.AsyncClient
        with (
            patch.dict(
                os.environ,
                {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"},
            ),
            patch(
                "workshop_ml.knowledge.httpx.AsyncClient",
                side_effect=lambda **kwargs: client(
                    transport=httpx.MockTransport(replies), **kwargs
                ),
            ),
        ):
            result = self.api.get("/recommend?goal=segmentation").json()
            self.assertEqual(result["generation_status"], "applied")
            self.assertNotEqual(result["matches"][0]["model"], "unet")
            self.assertEqual(
                result["matches"][0]["rationale"], knowledge.TEXT["fr"]["segmentation"]
            )
            self.assertEqual(len(result["matches"][0]["citations"]), 1)
            self.assertNotIn("rationale", result["matches"][1])
            for status in ("unavailable", "unavailable", "no_selection"):
                result = self.api.get("/recommend?goal=segmentation").json()
                self.assertEqual(result["matches"][0]["model"], "unet")
                self.assertEqual(result["generation_status"], status)

    def test_rag_ranks_related_papers_and_abstains_for_unstudied_ulcers(self):
        selected = []

        def rank(request):
            self.assertEqual(request.extensions["timeout"]["read"], 40)
            payload = json.loads(request.content)
            self.assertEqual(payload["options"]["num_batch"], 128)
            prompt = json.loads(payload["prompt"])
            self.assertTrue(prompt["target_unverified"])
            self.assertNotIn("ulcers", payload["prompt"])
            evidence = prompt["evidence"]
            candidate, paper = next(
                (item, paper)
                for item in reversed(evidence)
                for paper in item["papers"]
                if paper.get("reviewed_studies")
            )
            selected.append((candidate["model"], paper))
            ranking = {"model_id": candidate["id"], "paper_ids": [paper["id"]]}
            return httpx.Response(
                200, json={"response": json.dumps({"recommendations": [ranking]})}
            )

        client = httpx.AsyncClient
        with (
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"}),
            patch.object(
                httpx,
                "AsyncClient",
                side_effect=lambda **kw: client(transport=httpx.MockTransport(rank), **kw),
            ),
        ):
            response = self.api.post(
                "/recommend",
                json={"q": "ulcers in colonoscopy images", "annotations": "masks", "lang": "en"},
            )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual((result["route"], result["generation_status"]), ("rag", "applied"))
        first = result["matches"][0]
        self.assertEqual(len(first["citations"]), 1)
        citation = first["citations"][0]
        [(model, paper)] = selected
        self.assertEqual((model, paper["publication_id"]), (first["model"], citation["id"]))
        self.assertIn(citation, first["references"])
        self.assertEqual(
            paper["reviewed_studies"],
            [
                {
                    "study": card["id"],
                    "population": card["fields"]["population"].get("value", card["title"]),
                }
                for card in citation["studies"]
            ],
        )
        self.assertEqual(result["advice"]["status"], "insufficient_evidence")
        self.assertEqual(result["advice"]["candidates"], [])
        detailed = next(
            p
            for p in knowledge.ranking_papers(first, False)
            if p["publication_id"] == citation["id"]
        )
        self.assertIn("metrics", detailed["reviewed_studies"][0]["findings"])

    def test_expired_rag_budget_preserves_retrieved_bibliography(self):
        async def suspended_ranking(evidence):
            await asyncio.sleep(0)
            self.fail("An expired RAG deadline must cancel the suspended ranking")

        with (
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"}),
            patch.object(knowledge, "RAG_RESPONSE_BUDGET", 0),
            patch.object(knowledge.generator, "ainvoke", side_effect=suspended_ranking) as rank,
        ):
            response = self.api.post(
                "/recommend",
                json={"q": "ulcers in colonoscopy images", "annotations": "masks", "lang": "en"},
            )
        rank.assert_awaited_once()
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual((result["route"], result["generation_status"]), ("rag", "unavailable"))
        self.assertEqual(result["catalog_status"], "ok")
        self.assertTrue(any(model["references"] for model in result["matches"]))
        self.assertEqual(result["advice"]["status"], "insufficient_evidence")
        self.assertEqual(result["advice"]["candidates"], [])

    def test_first_cold_request_returns_the_bibliography_before_ollama_is_ready(self):
        descriptors = knowledge.validate_descriptors(
            {"q": "ulcers in colonoscopy images", "annotations": "masks"}
        )
        resident = Mock()
        resident.status = AsyncMock(return_value="warming")
        with (
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "medgemma2:26b"}),
            patch.object(knowledge.generator, "ainvoke", new_callable=AsyncMock) as rank,
        ):
            result = asyncio.run(knowledge.orchestrate(descriptors, resident))
        rank.assert_not_awaited()
        self.assertEqual((result["route"], result["generation_status"]), ("rag", "warming"))
        self.assertTrue(result["matches"][0]["references"])
