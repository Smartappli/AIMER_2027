import io
import json
import os
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import httpx
import torch
from mlflow import MlflowClient
from PIL import Image
from review_fixtures import SITES, segmentation_policies
from starlette.testclient import TestClient

from workshop_ml import explain, quality_audit, quality_gate, release, training, validation
from workshop_ml.federation import dataset_at_site
from workshop_ml.quality_data import file_hash, metadata, segmentation_inventory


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


class ReviewIntegrationTests(ThreeHospitalReviewCase):
    def test_release_review_and_real_mlflow_quarantine_with_retry(self):
        decision = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(decision["decision"], "approved")
        self.assertEqual(decision["samples"], 1)
        self.assertEqual(set(decision["sites"]), set(SITES))
        self.assertIn("instrument.dice.reference", decision["sites"]["gamma"]["metrics"])
        gamma = self.policy("gamma")
        config = json.loads(gamma.read_text())
        config["holdout"][0]["patient"] = "training"
        gamma.write_text(json.dumps(config))
        job = {
            **self.ctx,
            "candidate": "https://storage.invalid/frozen",
            "contributions": [],
            "parent_model": None,
            "lease": "one",
        }
        decisions = []

        def portal_handler(request):
            self.assertEqual(request.headers["Authorization"], "Bearer private-review")
            if request.url.path.endswith("claim/"):
                return httpx.Response(200, json={"job": job if not decisions else None})
            decisions.append(json.loads(request.content)["report"])
            return httpx.Response(200, json={})

        def object_handler(request):
            self.assertNotIn("Authorization", request.headers)
            return httpx.Response(200, content=self.candidate.read_bytes())

        with (
            httpx.Client(
                base_url="http://portal",
                transport=httpx.MockTransport(portal_handler),
                headers={"Authorization": "Bearer private-review"},
            ) as portal,
            httpx.Client(transport=httpx.MockTransport(object_handler)) as files,
        ):
            self.assertTrue(release.poll(portal, files))
            self.assertFalse(release.poll(portal, files))
        report = decisions[0]
        self.assertEqual(report["decision"], "quarantine")
        self.assertEqual(report["sites"]["gamma"]["reasons"], ["patient_overlap"])
        event = quality_audit.record(self.ctx, report)
        with patch.object(quality_audit, "deliver", side_effect=OSError("temporarily unavailable")):
            quality_audit.flush()
        quality_audit.flush()
        quality_audit.flush()
        client = MlflowClient(tracking_uri=self.uri)
        exp = client.get_experiment_by_name("aimer/model-quality")
        runs = client.search_runs([exp.experiment_id])
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].data.tags["site.gamma.reasons"], "patient_overlap")
        self.assertEqual(runs[0].data.tags["aimer.alert_id"], event)
        self.assertIn("site.alpha.instrument.dice.candidate", runs[0].data.metrics)
        self.assertNotIn("image.png", str(runs[0].data))
        with closing(quality_audit.connect()) as db:
            db.execute("UPDATE alerts SET delivered=0")
            db.commit()
        quality_audit.flush()
        self.assertEqual(len(client.search_runs([exp.experiment_id])), 1)

    def test_four_controls_and_incompatible_references(self):
        path = self.policy("alpha")
        source = json.loads(path.read_text())

        def check(edit, reason, ctx=None):
            config = json.loads(json.dumps(source))
            edit(config)
            path.write_text(json.dumps(config))
            report = validation.evaluate(
                ctx or self.ctx, self.candidate, None, "alpha", self.root / "review" / "alpha"
            )
            self.assertIn(reason, report["reasons"])

        check(lambda x: x["datasets"]["federation"].update(samples=9), "dataset_mismatch")
        check(lambda x: x["datasets"]["federation"].update(reviewers=["one"]), "annotation_review")
        check(
            lambda x: x["datasets"]["federation"].update(previous_class_counts=[0, 999]),
            "class_drift",
        )
        check(
            lambda x: x["datasets"]["federation"].update(previous_class_counts=[]),
            "invalid_inventory",
        )
        check(lambda x: x["holdout"].clear(), "insufficient_reference")
        check(lambda x: x.update(baseline_sha256="changed"), "reference_integrity")
        check(lambda x: x["limits"].update(dice=-1), "invalid_reference")
        check(
            lambda x: None, "policy_changed", {**self.ctx, "previous_policies": {"alpha": "other"}}
        )
        check(lambda x: None, "unreviewed_dataset", {**self.ctx, "dataset": "different"})
        model = self.network()
        with torch.no_grad():
            model.bias.fill_(-5)
        training.save_model(model, self.candidate, "resnet18", "unet", 1, metadata(self.snapshot))
        check(lambda x: x["limits"].update(relative_update=0), "update_norm")
        check(
            lambda x: x["limits"].update(relative_update=10, dice=0), "regression.instrument.dice"
        )
        self.candidate.write_bytes(b"invalid fixture format")
        check(lambda x: None, "unverifiable")

    def test_capped_reconstruction_and_leave_one_out(self):
        from workshop_ml.averaging import average_checkpoints, capped_weights

        self.assertEqual(capped_weights([2, 2, 100]), [2, 2, 4])
        parts = []
        for site in SITES:
            current = self.root / (site + ".safetensors")
            snapshot = segmentation_inventory(dataset_at_site(self.root / site))
            training.save_model(self.network(), current, "resnet18", "unet", 1, metadata(snapshot))
            parts.append({"site": site, "samples": 1, "path": current})
        context = {**self.ctx, "aggregate": True, "origin": "round"}
        avg = self.root / "avg"
        average_checkpoints(
            self.network(), self.seed, [c["path"] for c in parts], avg, lambda *_: None, [1, 1, 1]
        )
        self.assertEqual(
            quality_gate.assess(context, avg, self.seed, parts)["decision"], "approved"
        )
        report = quality_gate.assess(context, self.candidate, self.seed, parts)
        self.assertEqual(report["decision"], "quarantine")
        self.assertEqual(set(report["leave_one_out"]), set(SITES))
        self.assertIn("aggregation_mismatch", report["sites"]["alpha"]["reasons"])
        quality_audit.record(self.ctx, report)
        quality_audit.flush()
        parts[0]["samples"] = 5
        report = quality_gate.assess(context, avg, self.seed, parts)
        self.assertTrue(report["diagnostics_unavailable"])
        with self.assertRaises(ValueError):
            quality_gate.assess(context, avg, send=lambda *_: {})
        self.assertEqual(
            quality_gate.assess({**self.ctx, "origin": "unknown"}, avg)["decision"], "quarantine"
        )

    def test_protected_evaluation_endpoint_and_local_explanations(self):
        bogus = self.root / "unexpected.zip"
        with zipfile.ZipFile(bogus, "w") as archive:
            archive.writestr("surplus", "")
        with self.assertRaises(ValueError):
            quality_gate.unpack_review(bogus, self.root)
        with (
            patch.object(
                quality_gate.httpx,
                "post",
                return_value=httpx.Response(
                    200,
                    json={"metrics": [], "reasons": []},
                    request=httpx.Request("POST", "http://alpha"),
                ),
            ),
            self.assertRaises(ValueError),
        ):
            quality_gate.collect(self.ctx, self.candidate, None, self.endpoints, self.root)
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.post("/evaluate").status_code, 403)
        with patch.dict(os.environ, {"REVIEW_ACCESS_TOKEN": "quality", "REVIEW_MAX_BYTES": "8"}):
            kwargs = {"headers": {"Authorization": "Bearer quality"}}
            self.assertEqual(
                self.client.post("/evaluate", content=b"x" * 10, **kwargs).status_code, 413
            )
            self.assertEqual(
                self.client.post("/evaluate", content=b"broken", **kwargs).status_code, 400
            )
        with patch.dict(os.environ, {"REVIEW_ENDPOINTS": "{}"}), self.assertRaises(ValueError):
            quality_gate.endpoints()
        x = torch.zeros(3, 8, 8)
        x[:, :4, :4] = 1
        mask = torch.zeros(1, 8, 8)
        mask[:, :4, :4] = 1
        scores, _ = explain.occlusion(self.network(), x, mask, 2)
        self.assertGreater(scores["cells"][0]["probability_drop"], 0)
        self.assertEqual(scores["cells"][1]["probability_drop"], 0)
        with self.assertRaises(ValueError):
            explain.occlusion(self.network(), x, torch.zeros_like(mask))
        out = self.root / "explanation"
        with patch.object(explain, "network", self.network):
            explain.explain(
                self.candidate, self.root / "alpha/image.png", self.root / "alpha/mask.png", 0, out
            )
            with self.assertRaises(ValueError):
                explain.explain(
                    self.candidate,
                    self.root / "alpha/image.png",
                    self.root / "alpha/mask.png",
                    1,
                    out,
                )
        self.assertEqual(
            json.loads((out / "explanation.json").read_text())["checkpoint_sha256"],
            file_hash(self.candidate),
        )
        self.assertTrue((out / "occlusion.png").is_file())

    def test_native_round_rejects_bad_identity_shape_and_holdout(self):
        from types import SimpleNamespace

        from flwr.common import ndarrays_to_parameters

        from workshop_ml.round_review import RoundReview, signature

        tokens = {s: s + "-train" for s in SITES}
        with patch.dict(os.environ, {"FLOWER_SITE_TOKENS": "{}"}), self.assertRaises(ValueError):
            RoundReview(self.network(), "study", self.root)
        with patch.dict(os.environ, {"FLOWER_SITE_TOKENS": json.dumps(tokens)}):
            review = RoundReview(self.network(), "study", self.root)
        arrays = [p.detach().numpy() for p in self.network().parameters()]

        def result(arr):
            return SimpleNamespace(
                parameters=ndarrays_to_parameters(arr),
                num_examples=1,
                metrics={
                    "inventory": json.dumps(self.snapshot),
                    "site": "alpha",
                    "signature": signature(
                        tokens["alpha"], review.run + ".1", "alpha", self.snapshot, arr
                    ),
                },
            )

        for item in (result([arrays[0]]), result([arrays[1], arrays[0]]), result(arrays)):
            if item.parameters.tensors == result(arrays).parameters.tensors:
                item.metrics["signature"] = "mismatch"
            with self.assertRaisesRegex(ValueError, "contribution"):
                review.combine(1, [(None, item)])
        with self.assertRaisesRegex(ValueError, "Missing hospital"):
            review.combine(1, [])
        gamma = self.policy("gamma")
        cfg = json.loads(gamma.read_text())
        cfg["holdout"].clear()
        gamma.write_text(json.dumps(cfg))
        with self.assertRaisesRegex(ValueError, "quarantined"):
            review.combine(1, [(None, result(arrays))])
        self.assertEqual(review.parent, self.seed)

    def test_release_aggregate_transfer_and_service_recovery(self):
        ctx = {**self.ctx, "aggregate": True, "origin": "round"}
        approved = {"decision": "approved"}
        job = {
            **ctx,
            "lease": "approved",
            "candidate": "http://objects/candidate",
            "parent_model": {"url": "http://objects/parent"},
            "contributions": [{"site": "alpha", "samples": 1, "url": "http://objects/site"}],
        }
        calls = []

        def control(req):
            calls.append(req.url.path)
            return httpx.Response(200, json={"job": job})

        with (
            httpx.Client(
                base_url="http://control", transport=httpx.MockTransport(control)
            ) as portal,
            httpx.Client(
                transport=httpx.MockTransport(lambda req: httpx.Response(200, content=b"fixture"))
            ) as files,
            patch.object(release, "assess", return_value=approved) as check,
            patch.object(release, "record") as record,
        ):
            self.assertTrue(release.poll(portal, files))
            self.assertEqual(check.call_args.args[3][0]["samples"], 1)
            record.assert_not_called()
        with (
            patch.dict(os.environ, {"PORTAL_URL": "http://control", "MODEL_REVIEW_TOKEN": "test"}),
            patch.object(
                release,
                "poll",
                side_effect=[True, None, httpx.ConnectError("offline"), KeyboardInterrupt],
            ),
            patch.object(release, "flush"),
            patch.object(release, "time") as clock,
            self.assertRaises(KeyboardInterrupt),
        ):
            release.main()
        self.assertEqual(clock.sleep.call_count, 2)
        with patch.dict(os.environ, {"MLFLOW_TRACKING_URI": ""}):
            quality_audit.flush()

    def test_validation_rejects_nonfinite_tensors_and_invalid_references(self):
        from safetensors.torch import save_file

        model = self.network()
        with self.assertRaises(ValueError):
            validation.alias("../invalid")
        for state in (
            {"other": torch.ones(1)},
            {**model.state_dict(), "bias": torch.tensor([float("nan")])},
        ):
            save_file(state, str(self.candidate))
            with self.assertRaises(validation.ReviewFailure):
                validation.relative_update(self.candidate, self.seed)
        sample = {"image": self.root / "alpha/image.png", "mask": self.root / "alpha/mask.png"}
        with torch.no_grad():
            model.bias.fill_(float("nan"))
        with self.assertRaises(validation.ReviewFailure):
            validation.segmentation_scores(model, [sample])
        Image.new("L", (32, 32)).save(sample["mask"])
        with self.assertRaises(validation.ReviewFailure):
            validation.segmentation_scores(self.network(), [sample])
        with self.assertRaises(validation.ReviewFailure):
            validation.measure("unet-resnet18", self.seed, {}, {"task": "different"}, {})
        with self.assertRaises(ValueError):
            explain.occlusion(model, torch.ones(3, 8, 8), torch.ones(1, 8, 8))

    def test_real_detector_reference_and_per_device_regression(self):
        from safetensors.torch import load_file, save_file
        from ultralytics import YOLO

        from benchmarks.fixtures import HERE, render
        from workshop_ml.site_training import detector_identity

        model = YOLO(str(HERE / "tiny.yaml"))
        model.model.load_state_dict(load_file(str(HERE / "phantoms.safetensors")))
        model.model.names = {0: "cell", 1: "marker"}
        weights = self.root / "trusted.pt"
        model.save(weights)
        from review_fixtures import pin_fixture

        pin_fixture(weights)
        labels = [[0, 16, 16, 32, 32]]
        image = self.root / "field.png"
        render(64, 64, labels, 108).save(image)
        groups = {"scanner": [{"image": image, "planes": [labels]}]}
        with patch.dict(os.environ, {"COUNT_WEIGHTS": str(weights)}):
            template = quality_gate.model_for("count")
            seed = self.root / "detector"
            save_file({k: v.clone() for k, v in template.state_dict().items()}, str(seed))
            cfg = {"count_options": {"tile": 64, "overlap_px": 16}}
            meta = detector_identity(model)
            scores = validation.measure("count", seed, groups, meta, cfg)
            self.assertIn("recall", scores["scanner"])
            with self.assertRaises(validation.ReviewFailure):
                validation.measure("count", seed, groups, {**meta, "classes": "wrong"}, cfg)
            groups["scanner"][0]["planes"] = [[]]
            with self.assertRaises(validation.ReviewFailure):
                validation.measure("count", seed, groups, meta, cfg)
