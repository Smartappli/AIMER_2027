import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import httpx
from kb_fixtures import start
from langfuse import Langfuse
from mlflow import MlflowClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from starlette.testclient import TestClient

from workshop_ml import knowledge, observability, terminology, tracking
from workshop_ml.retrieval import retrieve


class ArticlePipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start()

    def test_documented_families_pubmed_and_abstract_search(self):
        with terminology.connect() as db:
            rows = retrieve(db, "classification", "resnet18")
            self.assertTrue(
                any("hfdocs/source/models/resnet.mdx" in r["source"] for r in rows[0]["references"])
            )
            self.assertTrue(
                any(r.get("abstract") and r["id"] == "1512.03385" for r in rows[0]["references"])
            )
            hits = retrieve(db, "segmentation", "previously unseen task")
            self.assertTrue(hits)
            self.assertTrue(
                any(r["id"] == "pmid:35840566" and r["abstract"] for r in hits[0]["references"])
            )

    def test_langchain_traces_and_cites_the_supplied_abstracts(self):
        exporter = InMemorySpanExporter()
        backend = Langfuse(
            public_key="pk-lf-integration-test",
            secret_key="local-test-value",
            base_url="http://127.0.0.1:1",
            span_exporter=exporter,
            tracer_provider=TracerProvider(),
        )
        self.addCleanup(backend.shutdown)
        env = {
            "LANGFUSE_BASE_URL": "http://127.0.0.1:1",
            "LANGFUSE_PUBLIC_KEY": "pk-lf-integration-test",
            "LANGFUSE_SECRET_KEY": "local-test-value",
            "OLLAMA_URL": "http://local",
            "OLLAMA_MODEL": "test",
        }

        def response(request):
            evidence = json.loads(json.loads(request.content)["prompt"])["evidence"]
            paper = evidence[0]["papers"][0]
            self.assertTrue(paper["abstract"] or paper["reviewed_studies"])
            return httpx.Response(
                200,
                json={
                    "response": json.dumps(
                        {
                            "recommendations": [
                                {
                                    "model_id": 0,
                                    "reason": "Comparer cette architecture sur les annotations locales.",
                                    "paper_ids": [paper["id"], "invalid-id"],
                                },
                            ]
                        }
                    )
                },
            )

        with (
            patch.dict(os.environ, env),
            patch.object(observability, "client", return_value=backend),
            patch.object(
                knowledge.httpx,
                "AsyncClient",
                return_value=httpx.AsyncClient(transport=httpx.MockTransport(response)),
            ),
        ):
            with TestClient(knowledge.app) as api:
                result = api.get("/recommend?goal=segmentation&model=unet").json()["matches"][0]
                self.assertEqual(len(result["citations"]), 1)
                self.assertEqual(result["rationale"], knowledge.TEXT["fr"]["segmentation"])
                self.assertEqual(
                    api.get("/retrieve?q=private-patient-marker").json()["literature"], []
                )
        backend.flush()
        spans = exporter.get_finished_spans()
        self.assertEqual(
            {s.name for s in spans},
            set(observability.STAGES) - observability.PROVIDER_STAGES - {"kag-agent", "cag-agent"},
        )
        root = next(s for s in spans if s.name == "literature-rag")
        children = [s for s in spans if s.context.trace_id == root.context.trace_id]
        self.assertEqual(len(children), 6)
        self.assertTrue(all(s.parent is not None for s in children if s is not root))
        exported = str([dict(s.attributes) for s in spans])
        self.assertNotIn("private-patient-marker", exported)
        self.assertNotIn("Comparer cette architecture", exported)
        self.assertIn(result["citations"][0]["id"], exported)
        handler = observability.LiteratureTrace(backend)
        identifier = uuid4()
        handler.on_chain_start({}, {}, run_id=identifier, name="literature-retrieval")
        handler.on_chain_error(ValueError("private-patient-marker"), run_id=identifier)
        backend.flush()
        self.assertNotIn(
            "private-patient-marker", str(exporter.get_finished_spans()[-1].attributes)
        )


class ExperimentTests(unittest.TestCase):
    def test_tracker_records_only_the_training_settings_used_by_each_operation(self):
        with tempfile.TemporaryDirectory() as tmp:
            uri = Path(tmp).as_uri()
            job = {
                "id": str(uuid4()),
                "task": "train_counter",
                "tenant_id": 11,
                "epochs": 4,
                "encoder": "resnet18",
                "decoder": "unet",
                "dataset": "private-dataset",
            }
            with patch.dict(
                os.environ, {"MLFLOW_TRACKING_URI": uri, "MLFLOW_ALLOW_FILE_STORE": "true"}
            ):
                client = MlflowClient(tracking_uri=uri)
                for assignment, detail in (
                    (job, {"operation": "train_counter", "epochs": "4"}),
                    (
                        {**job, "contributions": [{"url": "private-url"}]},
                        {"operation": "aggregation"},
                    ),
                    ({**job, "task": "count"}, {"operation": "count"}),
                ):
                    with self.subTest(detail=detail):
                        with tracking.worker_experiment(assignment) as run:
                            self.assertIsNotNone(run)
                        params = dict(client.get_run(run.id).data.params)
                        self.assertTrue(params.pop("pytorch"))
                        self.assertEqual(
                            params, {"task": assignment["task"], "device": "cpu", **detail}
                        )

    def test_real_mlflow_runs_are_scoped_and_closed_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            uri = Path(tmp).as_uri()
            with patch.dict(
                os.environ, {"MLFLOW_TRACKING_URI": uri, "MLFLOW_ALLOW_FILE_STORE": "true"}
            ):
                # Each attempt has its own lifecycle, including a failed retry.
                job = {
                    "id": str(uuid4()),
                    "tenant_id": 11,
                    "attempt": 1,
                    "task": "segment",
                    "encoder": "resnet18",
                    "device": "xpu:0",
                    "decoder": "unet",
                    "epochs": 2,
                    "lease": "private-lease",
                    "inputs": [{"url": "private-signed-url"}],
                }
                from workshop_ml.resources import ProcessResources

                with (
                    ProcessResources(track_transfers=True) as usage,
                    tracking.worker_experiment(job, usage) as first,
                ):
                    self.assertIsNotNone(first)
                    first.metric("train_bce", 0.5, 1)
                    for step, value in ((30, 70), (60, 85)):
                        first.resource_sample(
                            {"wall_seconds": step, "accelerator_device_percent": value}
                        )
                    usage.receive(17)
                with (
                    self.assertRaises(ValueError),
                    ProcessResources(track_transfers=True) as retry_usage,
                    tracking.worker_experiment({**job, "attempt": 2}, retry_usage) as retry,
                ):
                    raise ValueError("private-example")
                with tracking.worker_experiment(
                    {**job, "id": str(uuid4()), "tenant_id": 22, "task": "count", "device": "cpu"}
                ) as second:
                    second.metric("images_processed", 2)
                client = MlflowClient(tracking_uri=uri)
                stored = client.get_run(first.id)
                self.assertEqual(stored.info.status, "FINISHED")
                self.assertEqual(stored.data.metrics["train_bce"], 0.5)
                self.assertEqual(stored.data.metrics["network_received_bytes"], 17)
                self.assertGreater(stored.data.metrics["peak_rss_mib"], 0)
                self.assertEqual(client.get_run(retry.id).data.metrics["network_received_bytes"], 0)
                self.assertEqual(stored.data.params["encoder"], "resnet18")
                self.assertEqual(stored.data.params["device"], "xpu:0")
                self.assertEqual(
                    sorted(
                        (m.step, m.value)
                        for m in client.get_metric_history(first.id, "accelerator_device_percent")
                    ),
                    [(30, 70), (60, 85)],
                )
                self.assertNotIn("private-", str(stored.data))
                self.assertEqual(client.get_run(retry.id).info.status, "FAILED")
                self.assertEqual(client.get_run(retry.id).data.tags["aimer.attempt"], "2")
                self.assertNotEqual(
                    stored.info.experiment_id, client.get_run(second.id).info.experiment_id
                )
                with tracking.worker_experiment({**job, "tenant_id": None}) as disabled:
                    self.assertIsNone(disabled)

    def test_tracker_outage_allows_work_to_complete(self):
        with (
            patch.dict(os.environ, {"MLFLOW_TRACKING_URI": "http://invalid.local"}),
            patch.object(tracking, "start_run", side_effect=OSError),
        ):
            with tracking.experiment("test", {}, {}) as run:
                self.assertIsNone(run)
        client = MagicMock()
        client.log_metric.side_effect = OSError
        client.log_batch.side_effect = OSError
        client.set_terminated.side_effect = OSError
        run = tracking.TrackingRun(client, "test")
        run.metric("completed", 1)
        run.resource_sample({"wall_seconds": 1})
        run.finish("FINISHED")
