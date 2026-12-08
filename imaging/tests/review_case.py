"""In-process hospital evaluators with independent policy directories and a local MLflow store."""

import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import httpx
import torch
from PIL import Image
from review_fixtures import SITES, segmentation_policies
from starlette.testclient import TestClient

from workshop_ml import quality_gate, training
from workshop_ml.federation import dataset_at_site
from workshop_ml.quality_data import metadata, segmentation_inventory


class ThreeHospitalReviewCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.endpoints = {s: {"url": "http://" + s, "token": "fixture-" + s} for s in SITES}
        self.uri = (self.root / "mlruns").as_uri()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "REVIEW_ENDPOINTS": json.dumps(self.endpoints),
                    "QUALITY_AUDIT_DB": str(self.root / "audit.sqlite3"),
                    "MLFLOW_TRACKING_URI": self.uri,
                    "MLFLOW_ALLOW_FILE_STORE": "true",
                },
            )
        )
        for i, s in enumerate(SITES, 1):
            folder = self.root / s
            folder.mkdir()
            image = Image.new("RGB", (32, 32), (i * 25, 32, 8))
            image.save(folder / "image.png")
            mask = Image.new("L", (32, 32))
            mask.paste(255, (0, 0, i * 6, 32))
            mask.save(folder / "mask.png")
            (folder / "manifest.json").write_text(
                json.dumps({"cases": [{"image": "image.png", "mask": "mask.png"}]})
            )

        def network(*_):
            model = torch.nn.Conv2d(3, 1, 1)
            with torch.no_grad():
                model.weight.fill_(1)
                model.bias.fill_(0.1)
            return model

        self.network = network
        self.enterContext(patch.object(training, "network", network))
        self.seed = segmentation_policies(self.root, network())
        self.snapshot = segmentation_inventory(dataset_at_site(self.root / "alpha"))
        self.candidate = self.root / "candidate"
        training.save_model(
            network(), self.candidate, "resnet18", "unet", 1, metadata(self.snapshot)
        )
        self.ctx = {
            "id": "job",
            "attempt": 1,
            "round": 1,
            "study": "synthetic-research",
            "origin": "alpha",
            "dataset": "federation",
            "policy": "v1",
            "profile": "unet-resnet18",
            "aggregate": False,
            "previous_policies": {},
        }
        self.client = self.enterContext(TestClient(quality_gate.app))
        self.enterContext(patch.object(quality_gate.httpx, "post", side_effect=self.route))

    def route(self, url, *, content, headers, **kwargs):
        site = httpx.URL(url).host
        body = content.read()
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            context = json.loads(archive.read("context"))
            self.assertEqual(
                context["dataset"], self.ctx["dataset"] if context["origin"] == site else ""
            )
        with patch.dict(
            os.environ,
            {
                "REVIEW_SITE": site,
                "REVIEW_ACCESS_TOKEN": self.endpoints[site]["token"],
                "REVIEW_ROOT": str(self.root / "review" / site),
            },
        ):
            return self.client.post("/evaluate", content=body, headers=headers)

    def policy(self, site):
        return self.root / "review" / site / "v1" / "unet-resnet18" / "policy.json"
