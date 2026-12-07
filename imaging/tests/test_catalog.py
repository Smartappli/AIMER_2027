import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from starlette.testclient import TestClient

from atelier_ml import catalog, knowledge


class CatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.db = Path(tmp.name) / "catalog.sqlite3"
        catalog.build(cls.db)
        cls.api = TestClient(knowledge.app)

    def test_complete_real_registries_and_scoped_scientific_evidence(self):
        with sqlite3.connect(self.db) as db:
            rows = dict(db.execute("SELECT library,count(*) FROM documents GROUP BY library"))
            self.assertGreater(rows["timm"], 3000)
            self.assertEqual(rows["smp"], len(catalog.smp.MODEL_ARCHITECTURES_MAPPING))
            self.assertEqual(rows["smp-encoder"], len(catalog.smp.encoders.get_encoder_names()))
            self.assertEqual(
                db.execute("SELECT count(*) FROM documents WHERE refs='[]'").fetchone()[0], 0
            )
            self.assertIn("ResNet", str(catalog.retrieve(db, "classification", "resnet18")))
            self.assertEqual(catalog.retrieve(db, "all", "?"), [])
            self.assertIn("ieeexplore", str(catalog.retrieve(db, "segmentation", "manet")))
            refs = catalog.retrieve(db, "classification", "csatv2")[0]["references"]
            self.assertTrue(all(r["relation"] == "related-method" for r in refs))
            self.assertTrue(
                all("arxiv.org/abs/" in str(row) for row in catalog.retrieve(db, "segmentation"))
            )

    def test_four_languages_free_search_and_absence_of_direct_evidence(self):
        with patch.dict(os.environ, {"CATALOG_DB": str(self.db)}):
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
        with (
            patch.dict(
                os.environ,
                {"CATALOG_DB": str(self.db), "OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"},
            ),
            patch("atelier_ml.knowledge.httpx.AsyncClient") as http,
        ):
            response = MagicMock()
            response.json.return_value = {
                "response": json.dumps(
                    {
                        "recommendations": [
                            {"model_id": 99},
                            {
                                "model_id": 1,
                                "reason": "Comparez les niveaux de résolution.",
                                "paper_ids": [0, 999],
                            },
                            {"model_id": 0, "reason": "Sans source", "paper_ids": [999]},
                        ]
                    }
                )
            }
            post = AsyncMock(return_value=response)
            http.return_value.__aenter__.return_value.post = post
            result = self.api.get("/recommend?goal=segmentation").json()
            self.assertNotEqual(result["matches"][0]["model"], "unet")
            self.assertEqual(
                result["matches"][0]["rationale"], "Comparez les niveaux de résolution."
            )
            self.assertEqual(len(result["matches"][0]["citations"]), 1)
            self.assertNotIn("rationale", result["matches"][1])
            post.side_effect = httpx.ConnectError("offline")
            self.assertEqual(
                self.api.get("/recommend?goal=segmentation").json()["matches"][0]["model"], "unet"
            )
