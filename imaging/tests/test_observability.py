import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import MagicMock, patch
from uuid import uuid4

import httpx
from kb_fixtures import start
from langchain_core.runnables import RunnableLambda
from langfuse import Langfuse, propagate_attributes
from mlflow import MlflowClient
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SpanExportResult
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from starlette.testclient import TestClient

from workshop_ml import knowledge, observability, terminology, tracking
from workshop_ml.retrieval import retrieve


class TelemetrySDKTests(unittest.TestCase):
    """Real Langfuse/OTel, isolated provider and synthetic in-process requests."""

    marker = "SYNTH_ONLY_a83c"

    def setUp(self):
        self.exporter = InMemorySpanExporter()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "LANGFUSE_BASE_URL": "http://127.0.0.1:1",
                    "LANGFUSE_PUBLIC_KEY": f"pk-lf-tests-{uuid4().hex}",
                    "LANGFUSE_SECRET_KEY": "synthetic-only",
                    "LANGFUSE_TRACING_ENABLED": "true",
                    "LANGFUSE_SAMPLE_RATE": "1",
                    "OTEL_RESOURCE_ATTRIBUTES": "private.value=" + self.marker,
                    "OTEL_TRACES_SAMPLER": "always_on",
                    "OTEL_SDK_DISABLED": "false",
                    "LANGSMITH_TRACING": "false",
                    "LITERATURE_LIVE": "0",
                    "OLLAMA_URL": "http://127.0.0.1:1",
                    "OLLAMA_MODEL": "test",
                    "OLLAMA_PRELOAD": "0",
                },
            )
        )
        self.addCleanup(observability._client.cache_clear)
        original = trace.get_tracer_provider()

        def construct(**kwargs):
            self.provider = kwargs["tracer_provider"]
            self.assertIsNot(self.provider, original)
            return Langfuse(span_exporter=self.exporter, **kwargs)

        with patch.object(observability, "Langfuse", side_effect=construct):
            self.handler = observability.trace_config("literature-rag")["callbacks"][0]
        self.backend = self.handler.backend
        self.addCleanup(self.backend.shutdown)
        self.assertIs(trace.get_tracer_provider(), original)
        # Reuse the in-memory backend even if another test clears the cache.
        self.enterContext(patch.object(observability, "client", return_value=self.backend))

    def spans(self):
        self.backend.flush()
        spans = self.exporter.get_finished_spans()
        self.assertTrue(spans)
        for span in spans:
            self.assertTrue(span.context.is_valid)
            self.assertIsNotNone(span.end_time)
            self.assertGreaterEqual(span.end_time, span.start_time)
            self.assertEqual(span.instrumentation_scope.name, "langfuse-sdk")
            self.assertIn(span.name, observability.STAGES)
            self.assertEqual(
                span.attributes["langfuse.observation.type"], observability.STAGES[span.name]
            )
            self.assertFalse(span.events)
            self.assertFalse(span.links)
            self.assertNotIn(self.marker, span.to_json())
            self.assertNotIn(self.marker, repr(span.instrumentation_scope.attributes))
            self.assertNotIn("synthetic-only", span.to_json())
            for key in span.attributes:
                self.assertFalse(key.endswith((".input", ".output", ".stacktrace")), key)
        return spans

    def test_explicit_parentage_error_and_foreign_instrumentation(self):
        root, child, leaf = uuid4(), uuid4(), uuid4()
        for scope in ("google.adk", "gcp.vertex.agent", "unrelated.instrumentation"):
            tracer = self.provider.get_tracer(scope)
            with tracer.start_as_current_span("literature-rag") as foreign:
                foreign.set_attribute("gen_ai.prompt", self.marker)
        with (
            self.provider.get_tracer("ambient").start_as_current_span("foreign") as ambient,
            propagate_attributes(user_id=self.marker, metadata={"private": self.marker}),
        ):
            for uid, parent, stage in (
                (root, None, "literature-rag"),
                (child, root, "literature-synthesis"),
                (leaf, child, "kag-agent"),
            ):
                self.handler.on_chain_start(
                    {}, {"q": self.marker}, run_id=uid, parent_run_id=parent, name=stage
                )
            self.handler.on_chain_error(ValueError(self.marker), run_id=leaf)
            self.handler.on_chain_end({"advice": self.marker}, run_id=child)
            self.handler.on_chain_end({"route": "kag"}, run_id=root)
            self.assertIs(trace.get_current_span(), ambient)
        self.assertFalse(self.handler.observations)
        spans = self.spans()
        self.assertCountEqual(
            [s.name for s in spans], ["literature-rag", "literature-synthesis", "kag-agent"]
        )
        self.assertEqual({s.context.trace_id for s in spans}, {root.int})
        self.assertEqual(len({s.context.span_id for s in spans}), 3)
        by_name = {s.name: s for s in spans}
        parent = by_name["literature-rag"]
        middle = by_name["literature-synthesis"]
        failed = by_name["kag-agent"]
        self.assertEqual(middle.parent.span_id, parent.context.span_id)
        self.assertEqual(failed.parent.span_id, middle.context.span_id)
        self.assertIn("pipeline_error", failed.to_json())
        self.assertIn("ERROR", failed.to_json())

    def test_concurrent_traces_keep_their_own_ids_and_references(self):
        barrier = Barrier(6, timeout=10)

        def invoke(index):
            root, child = uuid4(), uuid4()
            self.handler.on_chain_start({}, {}, run_id=root, name="literature-rag")
            barrier.wait()
            self.handler.on_chain_start(
                {}, {}, run_id=child, parent_run_id=root, name="literature-retrieval"
            )
            pid = f"pmid:{6000 + index}"
            output = {"matches": [{"references": [{"id": pid, "title": self.marker}]}]}
            self.handler.on_chain_end(output, run_id=child)
            self.handler.on_chain_end(output, run_id=root)
            return root.int, pid

        with ThreadPoolExecutor(6) as pool:
            expected = dict(pool.map(invoke, range(6)))
        spans = self.spans()
        self.assertEqual(len(spans), 12)
        self.assertEqual({s.context.trace_id for s in spans}, set(expected))
        self.assertFalse(self.handler.observations)
        for tid, pid in expected.items():
            pair = {s.name: s for s in spans if s.context.trace_id == tid}
            parent = pair["literature-rag"]
            child = pair["literature-retrieval"]
            self.assertEqual(child.parent.span_id, parent.context.span_id)
            for span in (parent, child):
                self.assertEqual([p for p in expected.values() if p in span.to_json()], [pid])

    def test_real_routes_and_cag_fallback_with_synthetic_services(self):
        question = "Which models for polyps with external validation and Dice?"
        guide = "What is Dice?"
        diagnostics = {"graph_status": "not_requested", "vector_status": "unavailable"}
        with (
            patch.object(knowledge, "lookup", return_value=([], diagnostics)),
            patch.object(knowledge.pdf_synthesis, "summarize", return_value=None),
            patch.object(
                knowledge.ollama,
                "generate",
                side_effect=[({"passages": ["dice"]}, 0), httpx.ConnectError(self.marker)],
            ),
            TestClient(knowledge.app) as api,
        ):
            kag = api.post("/recommend", json={"q": question, "annotations": "masks"}).json()
            cag = api.post("/recommend", json={"q": guide, "lang": "en"}).json()
            fallback = api.post("/recommend", json={"q": guide, "lang": "en"}).json()
        self.assertEqual(kag["route"], "kag")
        self.assertEqual(cag["route"], "cag")
        self.assertEqual((fallback["route"], fallback["cag_status"]), ("rag", "unavailable"))
        spans = self.spans()
        exported = "\n".join(s.to_json() for s in spans)
        for private in (question, guide, cag["guidance"]):
            self.assertTrue(private)
            self.assertNotIn(private, exported)
        roots = [s for s in spans if s.name == "literature-rag"]
        guides = [s for s in spans if s.name == "cag-agent"]
        self.assertEqual((len(roots), len(guides)), (2, 2))
        self.assertEqual(len({s.context.trace_id for s in roots + guides}), 4)
        self.assertEqual(sum("applied" in s.to_json() for s in guides), 1)
        self.assertEqual(sum("pipeline_error" in s.to_json() for s in guides), 1)
        agents = [s for s in spans if s.name == "kag-agent"]
        self.assertEqual(len(agents), 1)
        kag_root = next(s for s in roots if s.context.trace_id == agents[0].context.trace_id)
        self.assertIn("kag", str(kag_root.attributes))
        fallback_root = next(s for s in roots if s is not kag_root)
        self.assertIn("cag_status", fallback_root.to_json())
        self.assertIn("unavailable", fallback_root.to_json())

    def test_failed_export_batch_does_not_break_next_trace(self):
        with patch.object(self.exporter, "export", return_value=SpanExportResult.FAILURE) as send:
            uid = uuid4()
            self.handler.on_chain_start({}, {}, run_id=uid, name="literature-rag")
            self.handler.on_chain_end({"route": "rag"}, run_id=uid)
            self.backend.flush()
            send.assert_called()
        self.assertFalse(self.handler.observations)
        self.assertFalse(self.exporter.get_finished_spans())
        retry = uuid4()
        self.handler.on_chain_start({}, {}, run_id=retry, name="cag-agent")
        self.handler.on_chain_end({"route": "cag"}, run_id=retry)
        self.assertEqual([s.context.trace_id for s in self.spans()], [retry.int])

    def test_callback_outage_preserves_response_and_original_exception(self):
        backend = MagicMock()
        backend.start_observation.side_effect = TimeoutError(self.marker)
        with (
            patch.object(observability, "client", return_value=backend),
            patch.object(knowledge.ollama, "generate", return_value=({"passages": ["dice"]}, 0)),
            TestClient(knowledge.app) as api,
            self.assertLogs(observability.__name__, "WARNING") as logs,
        ):
            result = api.post("/recommend", json={"q": "What is Dice?", "lang": "en"})
            self.assertEqual((result.status_code, result.json()["route"]), (200, "cag"))
            backend.start_observation.side_effect = None
            span = backend.start_observation.return_value
            span.update.side_effect = OSError(self.marker)
            span.end.side_effect = RuntimeError(self.marker)
            original = ValueError("synthetic pipeline failure")

            def fail(_):
                raise original

            with self.assertRaises(ValueError) as raised:
                RunnableLambda(fail).invoke({}, config=observability.trace_config("cag-agent"))
            self.assertIs(raised.exception, original)
            span.end.assert_called_once_with()
        self.assertNotIn(self.marker, repr(logs.output))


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
