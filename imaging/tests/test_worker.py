import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx
import torch
from PIL import Image
from safetensors import safe_open
from ultralytics import YOLO

from workshop_ml import worker


class WorkerTests(unittest.TestCase):
    def test_reviewed_download_verifies_complete_bytes_before_replacing_the_target(self):
        body = b"synthetic model data" * 100000
        url = "https://objects.invalid/approved"
        item = {"url": url, "sha256": hashlib.sha256(body).hexdigest()}
        target = self.root / "download"
        received = []
        with httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, content=body))
        ) as files:
            worker.download_reviewed(files, item, target, received.append)
            self.assertEqual(target.read_bytes(), body)
            self.assertEqual(sum(received), len(body))
        target.write_bytes(b"previous")
        with httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, content=b""))
        ) as files:
            for expected in (item["sha256"], hashlib.sha256(b"").hexdigest()):
                with self.assertRaises(worker.CheckpointContentMismatch):
                    worker.download_reviewed(files, {**item, "sha256": expected}, target)
        with self.assertRaises(worker.CheckpointDigestUnavailable):
            worker.download_reviewed(None, {"url": url}, target)

        def disconnected(_):
            raise httpx.ReadError("Connection closed")

        with (
            httpx.Client(transport=httpx.MockTransport(disconnected)) as files,
            self.assertRaises(httpx.ReadError),
        ):
            worker.download_reviewed(files, item, target)
        self.assertEqual(target.read_bytes(), b"previous")

    def test_training_and_aggregation_do_not_publish_an_unverified_checkpoint(self):
        parent = {
            "url": "http://objects/parent",
            "sha256": hashlib.sha256((self.root / "image.png").read_bytes()).hexdigest(),
        }
        wrong = {**parent, "sha256": hashlib.sha256(b"different fixture").hexdigest()}
        for reusable in (
            {"parent_model": {"url": parent["url"]}},
            {
                "parent_model": parent,
                "contributions": [{**parent, "samples": 1}, {**wrong, "samples": 2}],
            },
        ):
            with (
                self.subTest(reusable=reusable),
                patch.object(worker, "compute") as compute,
                patch("workshop_ml.averaging.average_checkpoints") as average,
            ):
                self.actions.clear()
                self.assertFalse(
                    worker.process(
                        self.portal, self.files, {**self.job, "task": "segment", **reusable}
                    )
                )
                compute.assert_not_called()
                average.assert_not_called()
                self.assertEqual([msg["action"] for msg in self.actions], ["failed"])
                self.assertIsNone(self.received)

    def test_authenticated_probe_and_heartbeat_never_claim_a_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            token = Path(tmp) / "worker.token"
            token.write_text("test-site-token\n")
            env = {
                "HOSPITAL_TOKEN_FILE": str(token),
                "HOSPITAL_SCHEMA": "north",
                "WORKER_NODE_ID": "node-a",
                "PORTAL_URL": "https://north.example",
                "HOSPITAL_HOST": "north.example",
            }
            with patch.dict(os.environ, env), patch("workshop_ml.worker.httpx.Client") as client:
                api = client.return_value.__enter__.return_value
                status = {"schema": "north", "node": "node-a", "online": False}
                reply = api.get.return_value
                reply.status_code = 200
                reply.json.return_value = status
                worker.check_connection(False, timeout=0)
                self.assertEqual(worker.portal_headers()["Authorization"], "Bearer test-site-token")
                with self.assertRaisesRegex(SystemExit, "not reported"):
                    worker.check_connection(True, timeout=0)
                reply.json.return_value = dict(status, online=True)
                worker.check_connection(True, timeout=0)
                reply.json.return_value = dict(status, schema="other")
                with self.assertRaisesRegex(SystemExit, "different hospital"):
                    worker.check_connection(False, timeout=0)
                for code in (403, 503):
                    reply.status_code = code
                    with self.assertRaisesRegex(SystemExit, str(code)):
                        worker.check_connection(False, timeout=0)
                api.get.side_effect = httpx.ConnectError("test")
                with self.assertRaisesRegex(SystemExit, "CA bundle"):
                    worker.check_connection(False, timeout=0)
                api.get.assert_called_with("/api/v1/worker/status/", params={"node": "node-a"})
                api.post.assert_not_called()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        torch.set_num_threads(1)
        self.job = {
            "id": "job",
            "lease": "unique",
            "task": "count",
            "epochs": 1,
            "encoder": "resnet18",
            "decoder": "unet",
            "inputs": [{"image": {"url": "http://objects/input", "suffix": ".png"}}],
        }
        self.actions = []
        self.received = None

        def control(req):
            self.assertEqual(req.headers["Authorization"], "Bearer site")
            if "claim" in req.url.path:
                return httpx.Response(200, json={"job": self.job})
            body = json.loads(req.content)
            self.actions.append(body)
            return httpx.Response(200, json={"url": "http://objects/output"})

        def objects(req):
            self.assertNotIn("Authorization", req.headers)
            if req.method == "PUT":
                self.received = req.content
                return httpx.Response(200)
            return httpx.Response(200, content=(self.root / "image.png").read_bytes())

        Image.new("RGB", (64, 64)).save(self.root / "image.png")
        self.portal = httpx.Client(
            base_url="http://control",
            headers={"Authorization": "Bearer site"},
            transport=httpx.MockTransport(control),
        )
        self.files = httpx.Client(transport=httpx.MockTransport(objects))
        self.addCleanup(self.portal.close)
        self.addCleanup(self.files.close)

    def test_worker_count_uses_private_signed_objects(self):
        path = self.root / "bench.pt"
        YOLO("yolo11n.yaml").save(path)
        from review_fixtures import pin_fixture

        pin_fixture(path)
        with patch.dict(os.environ, {"COUNT_WEIGHTS": str(path)}):
            self.assertTrue(worker.poll(self.portal, self.files))
        self.assertEqual(self.actions[-1]["action"], "done")
        self.assertEqual(json.loads(self.received)["cases"][0]["planes"][0]["count"], 0)
        metrics = self.actions[-1]["resources"]
        self.assertEqual(
            metrics["network_received_bytes"], (self.root / "image.png").stat().st_size
        )
        self.assertEqual(metrics["network_sent_bytes"], len(self.received))
        self.assertGreater(metrics["peak_rss_mib"], 0)
        self.assertTrue(all(b["lease"] == "unique" for b in self.actions))
        self.job = None
        self.assertIsNone(worker.poll(self.portal, self.files))

    def test_failures_are_reported_and_manifest_paths_checked(self):
        self.job["inputs"][0]["image"]["suffix"] = "../../invalid"
        self.assertFalse(worker.process(self.portal, self.files, self.job))
        self.assertEqual(self.actions[-1]["action"], "failed")
        self.assertEqual(self.actions[-1]["resources"]["network_sent_bytes"], 0)

    def test_segment_and_federated_execution(self):
        cases = [{"image": self.root / "image.png", "mask": self.root / "image.png"}]
        path = self.root / "weights.safetensors"
        self.job["task"] = "segment"
        self.job["device"] = os.environ.get("AIMER_TEST_TRAIN_DEVICE", "cpu")
        worker.compute(self.job, cases, path, lambda *_: None)
        with safe_open(path, framework="pt") as data:
            self.assertEqual(data.metadata()["decoder"], "unet")
        self.job.update(task="federated", study="study")
        (self.root / "manifest.json").write_text(
            json.dumps({"study": "study", "cases": [{"image": "image.png", "mask": "image.png"}]})
        )
        with (
            patch.dict(os.environ, {"FEDERATION_DATA_DIR": str(self.root)}),
            patch("workshop_ml.federation.launch_site") as launch,
        ):
            worker.compute(self.job, [], path, lambda *_: None)
            self.assertEqual(launch.call_args.args[0].study, "study")
            self.assertEqual(launch.call_args.args[0].device, self.job["device"])
        with self.assertRaises(ValueError):
            worker.compute({**self.job, "task": "unknown"}, cases, path, lambda *_: None)

    def test_poll_loop_and_heartbeat(self):
        with (
            patch.dict(
                os.environ,
                {
                    "HOSPITAL_HOST": "alpha.localhost",
                    "WORKER_MAX_JOBS": "1",
                    "PORTAL_URL": "http://portal",
                    "HOSPITAL_TOKEN": "s",
                },
            ),
            patch.object(
                worker,
                "poll",
                side_effect=[True, None, httpx.ConnectError("offline"), KeyboardInterrupt],
            ),
            patch.object(worker.time, "sleep") as pause,
            self.assertRaises(KeyboardInterrupt),
        ):
            worker.main()
        self.assertEqual(pause.call_count, 2)

        class ImmediateThread:
            def __init__(self, target, daemon):
                self.target = target

            def start(self):
                self.target()

            def join(self):
                pass

        for broken in (False, True):
            self.job.update(task="count")
            stops = MagicMock()
            stops.wait.side_effect = [False, True]
            lost = MagicMock()
            lost.is_set.return_value = broken

            def compute(job, cases, dest, progress, tracking=None, parent=None):
                for i in [0, 1, 2]:
                    progress(i, 2)
                dest.write_text("{}")

            oldpost = self.portal.post

            def post(path, **args):
                if broken and args["json"]["action"] == "heartbeat":
                    raise httpx.ConnectError("offline")
                return oldpost(path, **args)

            with (
                patch.object(
                    worker,
                    "threading",
                    Thread=ImmediateThread,
                    Event=MagicMock(side_effect=[stops, lost]),
                ),
                patch.object(worker, "compute", side_effect=compute),
                patch.object(self.portal, "post", side_effect=post),
            ):
                self.assertEqual(worker.process(self.portal, self.files, self.job), not broken)
