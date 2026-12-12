import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from kb_fixtures import start, synthetic
from starlette.testclient import TestClient

from workshop_ml import cag, evidence, kag, knowledge, observability, ollama, request_budget
from workshop_ml.descriptors import descriptors


class StudyRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start()
        synthetic(concept_label="polyp")

    def test_relational_question_requires_every_finding_in_the_same_reviewed_study(self):
        with TestClient(knowledge.app) as api:
            for question in (
                "Quels modèles pour segmenter des polypes en coloscopie avec une validation externe et un score de Dice ?",
                "Which models for polyps with external validation and Dice?",
                "Welke modellen voor poliepen met externe validatie en Dice?",
                "Welche Modelle für Polypen mit externer Validierung und Dice?",
            ):
                with self.subTest(question=question):
                    result = api.post(
                        "/recommend", json={"q": question, "annotations": "masks"}
                    ).json()
                    self.assertEqual(result["route"], "kag")
                    advice = result["advice"]
                    self.assertEqual(advice["required_fields"], ["external_validation", "metrics"])
                    self.assertEqual(
                        [(g["publication"], g["metric"]) for g in result["metric_comparisons"]],
                        [("2006.11392v4", "mean Dice")],
                    )
                    self.assertEqual(
                        {item["model"] for item in advice["candidates"]}, {"unet", "unetplusplus"}
                    )
                    for item in advice["candidates"]:
                        study = item["study"]
                        self.assertEqual(
                            (study["publication_id"], study["id"]), ("2006.11392", "colondb")
                        )
                        reviewed = evidence.approved_cards()[
                            "smp", item["model"], "2006.11392", "colondb"
                        ]
                        self.assertEqual(item["focus"], reviewed["fields"]["external_validation"])
                        self.assertEqual(
                            study["fields"]["metrics"]["passages"],
                            reviewed["fields"]["metrics"]["passages"],
                        )
            for question, model in (
                ("cell nuclei with external validation", "unetplusplus"),
                ("external validation", "unetplus"),
                ("Dice for ImageNet", "resnet18"),
            ):
                with self.subTest(question=question, model=model):
                    result = api.post("/recommend", json={"q": question, "model": model}).json()
                    self.assertEqual(result["route"], "kag")
                    self.assertEqual(result["advice"]["status"], "insufficient_evidence")
                    self.assertEqual(result["metric_comparisons"], [])

    def test_named_models_link_the_ontology_path_to_the_selected_publication(self):
        body = {
            "q": "Comparer U-Net et U-Net++ sur les polypes avec validation externe et Dice",
            "annotations": "masks",
        }
        with (
            TestClient(knowledge.app) as api,
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"}),
            patch.object(ollama, "generate", side_effect=AssertionError("Unexpected generation")),
        ):
            result = api.post("/recommend", json=body).json()
            self.assertEqual(
                (result["route"], result["graph_status"], result["generation_status"]),
                ("kag", "ready", "not_requested"),
            )
            candidates = result["advice"]["candidates"]
            self.assertEqual([item["model"] for item in candidates], ["unet", "unetplusplus"])
            for item in candidates:
                self.assertEqual(
                    item["concept_path"]["publication"], item["study"]["publication_id"]
                )
                self.assertEqual(item["concept_path"]["snomed_code"], "DEMO-B")
            with patch.object(kag.graph, "paths", return_value=({}, "unavailable")):
                result = api.post("/recommend", json=body).json()
                self.assertEqual(result["graph_status"], "unavailable")
                self.assertEqual(result["advice"]["status"], "candidates")
                self.assertNotIn("concept_path", result["advice"]["candidates"][0])

    def test_open_or_unsupported_qualifiers_keep_the_original_rag(self):
        with TestClient(knowledge.app) as api:
            for question in (
                "polyp segmentation",
                "polyp segmentation without external validation",
                "polyp segmentation with external validation or Dice",
                "ulcers and polyps with external validation",
                "polyp segmentation with external validation in independent hospitals",
            ):
                with self.subTest(question=question):
                    result = api.post(
                        "/recommend", json={"q": question, "annotations": "masks"}
                    ).json()
                    self.assertEqual(result["route"], "rag")
                    if question != "polyp segmentation":
                        self.assertEqual(result["advice"]["status"], "insufficient_evidence")

    def test_guide_failure_runs_rag_once_and_preserves_service_status(self):
        body = {"q": "What is Dice?", "lang": "en"}
        env = {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"}
        with TestClient(knowledge.app) as api, patch.dict(os.environ, env):
            with patch.object(
                ollama, "generate", side_effect=httpx.ConnectError("offline")
            ) as generate:
                data = api.post("/recommend", json=body).json()
                generate.assert_awaited_once()
                self.assertEqual(
                    (data["route"], data["cag_status"], data["catalog_status"]),
                    ("rag", "unavailable", "ok"),
                )
            for answer in (
                None,
                {},
                {"passages": []},
                {"passages": ["iou"]},
                {"passages": ["https://invalid"]},
                {"passages": [2]},
                {"passages": ["dice", "dice"]},
            ):
                with (
                    self.subTest(answer=answer),
                    patch.object(ollama, "generate", return_value=(answer, 0)),
                ):
                    data = api.post("/recommend", json=body).json()
                    self.assertEqual((data["route"], data["cag_status"]), ("rag", "no_selection"))
                    self.assertNotIn("guide", data)
            with patch.dict(os.environ, {"OLLAMA_URL": "", "OLLAMA_MODEL": ""}):
                data = api.post("/recommend", json=body).json()
                self.assertEqual((data["route"], data["cag_status"]), ("rag", "disabled"))
            for question, incomplete in (
                ("Compare Dice and IoU", ["dice"]),
                ("Define Dice and IoU", ["overlap_relation"]),
            ):
                with patch.object(
                    ollama, "generate", return_value=({"passages": incomplete}, None)
                ):
                    result = api.post("/recommend", json={"q": question}).json()
                    self.assertEqual(
                        (result["route"], result["cag_status"]), ("rag", "no_selection")
                    )

    def test_expired_optional_reads_still_return_the_local_catalogue_after_cag(self):
        with (
            TestClient(knowledge.app) as api,
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_PRELOAD": "0"}),
            patch.object(ollama, "generate", side_effect=httpx.ReadTimeout("slow model")),
            patch.object(request_budget, "time") as clock,
        ):
            clock.monotonic.return_value = float("inf")
            answer = api.post("/recommend", json={"q": "What is Dice?", "goal": "segmentation"})
        self.assertEqual(answer.status_code, 200)
        data = answer.json()
        self.assertEqual((data["route"], data["cag_status"]), ("rag", "unavailable"))
        self.assertEqual((data["catalog_status"], data["vector_status"]), ("ok", "unavailable"))


class OllamaStartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_an_identical_search_can_recover_after_a_failed_or_cancelled_ranking(self):
        with patch.object(ollama, "preload", return_value=True):
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            self.addAsyncCleanup(resident.close)
            evidence = {"paper": 1}
            generate = AsyncMock(
                side_effect=[
                    httpx.ConnectError("restarting"),
                    asyncio.CancelledError(),
                    {"recommendations": []},
                ]
            )
            with self.assertRaises(httpx.ConnectError):
                await resident.rank(evidence, generate, wait=1)
            with self.assertRaises(asyncio.CancelledError):
                await resident.rank(evidence, generate, wait=1)
            for _ in range(2):
                self.assertEqual(
                    await resident.rank(evidence, generate, wait=1), (True, {"recommendations": []})
                )
            self.assertEqual(generate.await_count, 3)

    async def test_interrupted_preload_keeps_the_first_browser_request_pending(self):
        with patch.object(
            ollama, "preload", new=AsyncMock(side_effect=[None, None, None, True])
        ) as preload:
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            self.addAsyncCleanup(resident.close)
            for attempt, expected in enumerate(("warming", "warming", "unavailable"), 1):
                await resident.task
                self.assertEqual(await resident.status(), expected)
                self.assertEqual(await resident.status(), expected)
                self.assertEqual(preload.await_count, attempt)
                resident.next_check = -1
                self.assertEqual(await resident.status(), "warming")
            await resident.task
            with patch.object(httpx, "AsyncClient") as factory:
                factory.return_value.__aenter__.return_value.get.return_value = httpx.Response(
                    200,
                    json={"models": [{"name": ollama.DEFAULT_MODEL}]},
                    request=httpx.Request("GET", "http://local/api/ps"),
                )
                self.assertEqual(await resident.status(), "ready")
            self.assertEqual(resident.preload_failures, 0)

    async def test_polls_share_one_ranking_and_do_not_block_on_slow_generation(self):
        release = asyncio.Event()

        async def generate(evidence):
            await release.wait()
            return {"recommendations": [evidence["paper"]]}

        with patch.object(ollama, "preload", new=AsyncMock(return_value=True)):
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            self.addAsyncCleanup(resident.close)
            run = AsyncMock(side_effect=generate)
            for value in (1, 1, 2, 3):
                self.assertEqual(await resident.rank({"paper": value}, run, wait=0), (False, None))
            self.assertEqual(run.await_count, 2)
            release.set()
            self.assertEqual(
                await resident.rank({"paper": 1}, run, wait=1), (True, {"recommendations": [1]})
            )
            self.assertEqual(
                await resident.rank({"paper": 2}, run, wait=1), (True, {"recommendations": [2]})
            )
            self.assertEqual(run.await_count, 2)

    async def test_first_request_can_retry_a_preload_that_failed_while_idle(self):
        loop = asyncio.get_running_loop()
        with patch.object(ollama, "preload", side_effect=[False, True]) as preload:
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            try:
                await resident.task
                with patch.object(loop, "time", return_value=loop.time() + 60):
                    self.assertEqual(await resident.status(), "warming")
                    self.assertEqual(await resident.status(), "warming")
                await resident.task
                self.assertEqual(preload.await_count, 2)
            finally:
                await resident.close()

    async def test_failed_preload_throttles_immediate_retries(self):
        with patch.object(ollama, "preload", return_value=False) as preload:
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            try:
                await resident.task
                self.assertEqual(await resident.status(), "unavailable")
                self.assertEqual(await resident.status(), "unavailable")
                preload.assert_awaited_once()
            finally:
                await resident.close()

    async def test_preload_and_generation_share_runner_settings(self):
        requests = []
        loaded = asyncio.Event()

        def respond(request):
            payload = json.loads(request.content)
            requests.append(payload)
            loaded.set()
            return httpx.Response(200, json={"done": True, "response": "{}"})

        real_client = httpx.AsyncClient
        environment = {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "", "OLLAMA_PRELOAD": ""}
        with (
            patch.dict(os.environ, environment),
            patch.object(
                httpx,
                "AsyncClient",
                side_effect=lambda **kw: real_client(transport=httpx.MockTransport(respond), **kw),
            ),
        ):
            async with ollama.lifespan(None):
                await asyncio.wait_for(loaded.wait(), 2)
                await ollama.generate({"prompt": "select", "keep_alive": "5m"})
            warmup, selection = requests
            self.assertEqual(warmup["options"]["num_predict"], 1)
            self.assertTrue(warmup["prompt"])
            self.assertFalse(warmup["think"])
            self.assertEqual(warmup["model"], "medgemma2:26b")
            for key in ("model", "keep_alive"):
                self.assertEqual(warmup[key], selection[key])
            self.assertEqual(selection["options"], {"num_batch": 128, "use_mmap": True})
            self.assertEqual(warmup["options"], {**selection["options"], "num_predict": 1})
            self.assertEqual(selection["keep_alive"], -1)
            with patch.dict(os.environ, {"OLLAMA_PRELOAD": "0"}):
                async with ollama.lifespan(None):
                    self.assertFalse(ollama.keep_loaded("medgemma2:26b"))
            self.assertEqual(len(requests), 2)

    async def test_cold_requests_share_warmup_and_an_evicted_model_is_warmed_again(self):
        release = asyncio.Event()

        async def prime(*_):
            await release.wait()
            return True

        with patch.object(ollama, "preload", side_effect=prime) as preload:
            resident = ollama.ResidentModel("http://local", ollama.DEFAULT_MODEL)
            try:
                self.assertEqual(
                    await asyncio.gather(resident.status(), resident.status()),
                    ["warming", "warming"],
                )
                preload.assert_awaited_once()
                release.set()
                await resident.task
                real_client = httpx.AsyncClient
                models = [{"name": ollama.DEFAULT_MODEL}]

                def process_list(request):
                    self.assertEqual(request.url.path, "/api/ps")
                    return httpx.Response(200, json={"models": models})

                with patch.object(
                    httpx,
                    "AsyncClient",
                    side_effect=lambda **kw: real_client(
                        transport=httpx.MockTransport(process_list), **kw
                    ),
                ):
                    self.assertEqual(await resident.status(), "ready")
                    models.clear()
                    resident.next_check = 0
                    self.assertEqual(await resident.status(), "warming")
                    await resident.task
                    self.assertEqual(preload.await_count, 2)
            finally:
                await resident.close()


class GuideRoutingTests(unittest.TestCase):
    def test_slow_live_search_keeps_completed_catalogue_and_provider_results(self):
        body = descriptors({"q": "What is Dice?"})
        local = AsyncMock(return_value=([], {"graph_status": "ready", "vector_status": "ready"}))
        pubmed = {"source": "pubmed", "status": "ok", "publications": []}

        async def unresponsive(*args):
            await asyncio.Event().wait()

        with (
            patch.dict(os.environ, {"OLLAMA_URL": "", "LITERATURE_LIVE": "1"}),
            patch.object(knowledge, "RAG_RESPONSE_BUDGET", 0.1),
            patch.object(knowledge.catalogue_agent, "ainvoke", local),
            patch.object(
                knowledge.agents.arxiv_agent, "ainvoke", side_effect=unresponsive
            ) as arxiv,
            patch.object(knowledge.agents.pubmed_agent, "ainvoke", return_value=pubmed) as live,
        ):
            result = asyncio.run(knowledge.orchestrate(body))

        self.assertEqual(result["catalog_status"], "ok")
        self.assertEqual(
            result["literature"],
            [
                {
                    "source": "arxiv",
                    "status": "unavailable",
                    "publications": [],
                    "limit": 4,
                    "attempts": [],
                },
                pubmed,
            ],
        )
        for search in (local, arxiv, live):
            search.assert_awaited_once()

    def test_stalled_catalogue_retries_once_with_expired_optional_reads(self):
        async def run():
            attempts = 0

            async def lookup(func, inputs):
                nonlocal attempts
                attempts += 1
                if attempts == 1:
                    await asyncio.Event().wait()
                with self.assertRaises(httpx.TimeoutException):
                    request_budget.remaining_timeout(12)
                return [], {"graph_status": "unavailable", "vector_status": "unavailable"}

            with (
                patch.dict(os.environ, {"LITERATURE_LIVE": "0", "OLLAMA_URL": ""}),
                patch.object(knowledge, "RAG_RESPONSE_BUDGET", 0.1),
                patch.object(knowledge.asyncio, "to_thread", side_effect=lookup),
            ):
                result = await knowledge.orchestrate(descriptors({"q": "research publications"}))
            self.assertEqual(attempts, 2)
            self.assertEqual(
                (result["catalog_status"], result["vector_status"]), ("ok", "unavailable")
            )

        asyncio.run(run())

    def test_cag_trace_records_only_the_bounded_result_metadata(self):
        backend = MagicMock()
        config = {"run_name": "cag-agent", "callbacks": [observability.LiteratureTrace(backend)]}
        with (
            TestClient(knowledge.app) as api,
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_PRELOAD": "0"}),
            patch.object(knowledge, "trace_config", return_value=config),
            patch.object(
                ollama, "generate", new=AsyncMock(return_value=({"passages": ["dice"]}, 0))
            ),
        ):
            data = api.post("/recommend", json={"q": "What is Dice?", "lang": "en"}).json()
        metadata = backend.start_observation.return_value.update.call_args.kwargs["metadata"]
        self.assertEqual((metadata["route"], metadata["generation_status"]), ("cag", "applied"))
        self.assertNotIn(data["guidance"], str(metadata))
        self.assertNotIn("What is Dice?", str(metadata))

    def test_slow_guide_and_all_optional_reads_share_one_deadline(self):
        async def run():
            guide_started = []

            async def fail_guide(*args, **kwargs):
                guide_started.append(asyncio.get_running_loop().time())
                raise httpx.ReadTimeout("slow model")

            async def read_catalogue(inputs, config):
                remaining = request_budget.remaining_timeout(12)
                self.assertLessEqual(inputs["rag_deadline"], guide_started[0] + 8)
                self.assertLessEqual(remaining, 6)
                self.assertGreater(remaining, 0)
                # The same cutoff follows the request into its synchronous catalogue worker.
                cutoff = await asyncio.to_thread(request_budget.retrieval_deadline.get)
                with patch.object(request_budget.time, "monotonic", return_value=cutoff + 0.01):
                    for _ in ("model vectors", "encoder fallback", "PDF vectors", "graph"):
                        with self.assertRaises(httpx.TimeoutException):
                            request_budget.remaining_timeout(12)
                return {"route": "rag", "cag_status": inputs["cag_status"]}

            with (
                patch.dict(os.environ, {"OLLAMA_URL": "http://local"}),
                patch.object(knowledge, "RAG_RESPONSE_BUDGET", 8),
                patch.object(cag, "agent", ainvoke=AsyncMock(side_effect=fail_guide)),
                patch.object(knowledge, "pipeline", ainvoke=AsyncMock(side_effect=read_catalogue)),
            ):
                return await knowledge.orchestrate(descriptors({"q": "What is Dice?"}))

        self.assertEqual(asyncio.run(run()), {"route": "rag", "cag_status": "unavailable"})
        self.assertEqual(request_budget.remaining_timeout(12), 12)

    def test_math_relations_are_not_reduced_to_metric_names(self):
        for operator in ("=", "≥", "≠"):
            with self.subTest(operator=operator):
                relation = f"Dice {operator} IoU"
                self.assertIsNone(kag.plan(descriptors({"q": f"{relation} for U-Net++ on polyps"})))
                self.assertIsNone(cag.plan(descriptors({"q": f"What is {relation}?"})))
        study = kag.plan(descriptors({"q": "Dice and IoU for U-Net++ on polyps"}))
        self.assertEqual(study.models, ("unetplusplus",))
        self.assertEqual(study.metrics, {"dice", "iou"})

    def test_resident_model_receives_a_versioned_public_prefix_and_only_canonical_requests(self):
        calls = []

        def generate(request):
            payload = json.loads(request.content)
            calls.append(payload)
            query = json.loads(payload["prompt"])
            result = {"passages": query["topics"]}
            return httpx.Response(
                200,
                json={
                    "response": json.dumps(result),
                    "prompt_eval_cached_count": 64 if len(calls) == 2 else 0,
                },
            )

        real_client = httpx.AsyncClient
        env = {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "", "OLLAMA_PRELOAD": "0"}
        with (
            TestClient(knowledge.app) as api,
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, env),
            patch.object(
                httpx,
                "AsyncClient",
                side_effect=lambda **kw: real_client(transport=httpx.MockTransport(generate), **kw),
            ),
            patch.object(knowledge, "pipeline") as rag,
        ):
            rag.ainvoke = AsyncMock(
                side_effect=AssertionError("Unexpected retrieval for a guide answer")
            )
            for lang, question in (
                ("fr", "Qu’est-ce que le Dice ?"),
                ("de", "Vergleiche Dice und IoU"),
            ):
                data = api.post("/recommend", json={"q": question, "lang": lang}).json()
                self.assertEqual(
                    (data["route"], data["catalog_status"], data["matches"]),
                    ("cag", "not_requested", []),
                )
                self.assertTrue(data["guide"]["url"].startswith("https://doi.org/"))
                self.assertNotIn(question, str(calls[-1]))
            self.assertEqual(calls[0]["model"], "medgemma2:26b")
            self.assertIs(calls[0]["think"], False)
            self.assertEqual(calls[0]["system"], calls[1]["system"])
            self.assertEqual(data["guide"]["cached_tokens"], 64)
            self.assertIn("Schnittmenge", data["guidance"])
            guide_file = Path(tmp) / "guide.json"
            guide_file.write_bytes(
                cag.GUIDE.read_bytes().replace(
                    b"Dice measures overlap.", b"Dice quantifies overlap."
                )
            )
            with (
                patch.object(cag, "GUIDE", guide_file),
                patch.dict(os.environ, {"OLLAMA_MODEL": "next"}),
            ):
                changed = api.post("/recommend", json={"q": "What is Dice?", "lang": "en"}).json()
            self.assertNotEqual(data["guide"]["edition"], changed["guide"]["edition"])
            self.assertIn("Dice quantifies overlap.", changed["guidance"])
            self.assertNotEqual(calls[1]["system"], calls[2]["system"])
            self.assertEqual(calls[2]["model"], "next")
            self.assertNotIn("think", calls[2])
            rag.ainvoke.assert_not_awaited()

    def test_ambiguous_study_private_or_discovery_requests_do_not_use_the_guide(self):
        for body in (
            {"q": "Dice"},
            {"q": "Compare Dice"},
            {"q": "What is Dice for private cohort zephyr?"},
            {"q": "What is Dice?", "public_query": "medical imaging"},
            {"q": "What is Dice?", "model": "unet"},
            {"q": "What is Dice?", "data_status": "partial"},
            {"q": "Latest studies on Dice and IoU"},
        ):
            with self.subTest(body=body):
                self.assertIsNone(cag.plan(descriptors(body)))
        for lang, question in (
            ("en", "Compare precision and recall"),
            ("nl", "Wat is de precisie?"),
        ):
            self.assertIsNotNone(cag.plan(descriptors({"lang": lang, "q": question})))
        self.assertIsNone(kag.plan(descriptors({"q": "What is external validation?"})))
        self.assertIsNone(kag.plan(descriptors({"q": "Dice for ResNet-18.a1_in1k on ImageNet"})))
        self.assertIsNone(kag.plan(descriptors({"q": "Dice for U-Net", "model": "unetplusplus"})))
        self.assertIsNone(kag.plan(descriptors({"q": "Dice for polyps", "data_status": "partial"})))
