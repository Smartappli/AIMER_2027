import json
import os
import unittest
from unittest.mock import Mock, patch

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
