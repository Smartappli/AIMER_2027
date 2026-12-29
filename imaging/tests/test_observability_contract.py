"""Synthetic callback contracts. No catalogue, credentials, LLM or network required."""

import asyncio
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from threading import Barrier, Lock
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

from workshop_ml import observability as obs

MARK = "SYNTH_ONLY_7ef2"
ENV = {
    "LANGFUSE_BASE_URL": "http://127.0.0.1:1",
    "LANGFUSE_PUBLIC_KEY": "pk-lf-synthetic",
    "LANGFUSE_SECRET_KEY": MARK,
}
EMPTY = {"matches": 0, "publication_ids": [], "literature_sources": {}}


class Recorder:
    def __init__(self):
        self.spans = []
        self.lock = Lock()

    def start_observation(self, **kwargs):
        span = Mock()
        span.start = kwargs
        span.id = uuid4().hex[:16]
        span.trace_id = kwargs["trace_context"]["trace_id"]
        with self.lock:
            self.spans.append(span)
        return span


class CallbackTests(unittest.TestCase):
    def setUp(self):
        self.backend = Recorder()
        self.handler = obs.LiteratureTrace(self.backend)

    def tearDown(self):
        self.assertFalse(self.handler.observations)
        self.assertFalse(getattr(self.handler, "names", {}))
        for span in self.backend.spans:
            span.end.assert_called_once_with()

    def begin(self, name, parent=None):
        uid = uuid4()
        self.handler.on_chain_start(
            {"text": MARK},
            {"prompt": MARK},
            run_id=uid,
            parent_run_id=parent,
            name=name,
            tags=[MARK],
            metadata={"tenant": MARK},
        )
        return uid

    def complete(self, name, result):
        uid = self.begin(name)
        self.handler.on_chain_end(result, run_id=uid, inputs={"query": MARK})
        span = self.backend.spans[-1]
        self.assertEqual(
            span.start,
            {"name": name, "as_type": obs.STAGES[name], "trace_context": {"trace_id": uid.hex}},
        )
        span.update.assert_called_once()
        self.assertNotIn(MARK, repr(span.mock_calls))
        self.assertEqual(set(span.update.call_args.kwargs), {"metadata"})
        return span.update.call_args.kwargs["metadata"]

    def test_exact_metadata_and_bounded_sorted_public_ids(self):
        ids = [f"pmid:{i}" for i in range(1, 50)] + ["1512.03385", "0704.0001"]
        data = {
            "matches": [{"references": [{"id": i, "abstract": MARK} for i in ids[::-1] + ids]}],
            "literature": [
                {"source": "pubmed", "status": "ok", "publications": [{"title": MARK}]},
                {"source": MARK, "status": "ok", "publications": []},
                {"source": "arxiv", "status": MARK, "publications": []},
            ],
            "route": "kag",
            "vector_status": "ready",
            "generation_status": "not_requested",
            "advice": {"concept_path": MARK},
            "pdf_synthesis": MARK,
            "article_passages": [MARK],
            "signed_url": MARK,
            "image": MARK.encode(),
        }
        self.assertEqual(
            self.complete("literature-rag", data),
            {
                "matches": 1,
                "publication_ids": sorted(ids)[:40],
                "literature_sources": {"pubmed": {"status": "ok", "count": 1}},
                "route": "kag",
                "vector_status": "ready",
                "generation_status": "not_requested",
            },
        )

    def test_bad_ids_and_nested_types_do_not_hide_valid_references(self):
        bad = [
            MARK,
            "pmid:１２",
            "pmid:0",
            "pmid:1234567890",
            "pmid:1\n",
            "pmid:1?" + MARK,
            "2413.12345",
            "2401.12345v2",
            "doi:10.0000/" + MARK,
            None,
            [],
            {},
            123,
        ]
        rows = [None, {}, {"references": None}, {"references": [None, {}, "bad"]}]
        rows.append({"references": [{"id": x} for x in bad + ["pmid:42"]]})
        data = {
            "matches": rows,
            "literature": [None, {"source": []}, {"source": "pubmed", "status": "ok"}],
            "route": [],
            "vector_status": {},
            "generation_status": MARK,
            "cag_status": 1,
        }
        self.assertEqual(
            self.complete("literature-search", data),
            {**EMPTY, "matches": 4, "publication_ids": ["pmid:42"]},
        )

    def test_malformed_envelopes(self):
        for result in (None, MARK, [], {"matches": 2}, {"matches": None, "literature": 0}):
            with self.subTest(result=result):
                self.assertEqual(self.complete("literature-rag", result), EMPTY)

    def test_generation_advice_and_guide_are_not_retrieval_results(self):
        data = {
            "matches": [{"references": [{"id": "pmid:77"}]}],
            "guide": {"passages": [MARK]},
            "guidance": MARK,
            "response": MARK,
            "candidates": [{"study": MARK}],
            "route": "cag",
            "generation_status": "applied",
        }
        for stage in ("local-generation", "kag-agent"):
            self.assertEqual(self.complete(stage, data), EMPTY)
        self.assertEqual(
            self.complete("cag-agent", data),
            {**EMPTY, "route": "cag", "generation_status": "applied"},
        )

    def test_rag_fallback_and_status_allowlists(self):
        for status in ("disabled", "unavailable", "warming", "no_selection"):
            facts = {"route": "rag", "cag_status": status, "generation_status": status}
            self.assertEqual(self.complete("literature-rag", facts), {**EMPTY, **facts})
        for field in ("route", "generation_status", "cag_status", "vector_status"):
            self.assertEqual(self.complete("literature-synthesis", {field: MARK}), EMPTY)

    def test_all_provider_agents_only_report_their_own_counts(self):
        for source in obs.LABELS:
            stage = f"{source}-retrieval-agent"
            for status in ("ok", "unavailable", "local_only", "busy"):
                item = {"source": source, "status": status, "publications": [MARK], "route": "rag"}
                counts = {source: {"status": status, "count": 1}}
                self.assertEqual(
                    self.complete(stage, item), {**EMPTY, "literature_sources": counts}
                )
            other = next(key for key in obs.LABELS if key != source)
            self.assertEqual(self.complete(stage, {**item, "source": other}), EMPTY)
            self.assertEqual(self.complete(stage, {**item, "publications": MARK}), EMPTY)

    def test_unknown_stages_and_invalid_run_ids_are_ignored(self):
        cases = ((MARK, uuid4()), ([], uuid4()), ("cag-agent", UUID(int=0)), ("cag-agent", MARK))
        for name, uid in cases:
            self.handler.on_chain_start({}, {}, run_id=uid, name=name)
            self.handler.on_chain_end({}, run_id=uid)
        self.assertFalse(self.backend.spans)

    def test_error_type_message_and_arguments_are_private(self):
        uid = self.begin("cag-agent")
        error = type(MARK, (RuntimeError,), {})(MARK)
        self.handler.on_chain_error(error, run_id=uid, inputs=MARK)
        self.backend.spans[0].update.assert_called_once_with(
            level="ERROR", status_message="pipeline_error"
        )

    def test_start_failure_leaves_no_state_and_next_request_works(self):
        with (
            patch.object(self.backend, "start_observation", side_effect=TimeoutError(MARK)),
            self.assertLogs(obs.__name__, "WARNING") as logs,
        ):
            uid = self.begin("literature-rag")
            self.handler.on_chain_end({}, run_id=uid)
        self.assertNotIn(MARK, repr(logs.output))
        self.assertFalse(self.handler.observations)
        self.assertEqual(self.complete("cag-agent", {}), EMPTY)

    def test_update_and_end_failures_never_replace_pipeline_outcome(self):
        for failed in (False, True):
            uid = self.begin("literature-rag")
            span = self.backend.spans[-1]
            span.update.side_effect = ValueError(MARK)
            span.end.side_effect = OSError(MARK)
            with self.assertLogs(obs.__name__, "WARNING") as logs:
                if failed:
                    self.handler.on_chain_error(asyncio.CancelledError(MARK), run_id=uid)
                else:
                    self.handler.on_chain_end({}, run_id=uid)
            self.assertNotIn(MARK, repr(logs.output))
            self.assertEqual(len(logs.records), 2)
            self.assertTrue(all(record.exc_info is None for record in logs.records))
            span.update.assert_called_once()
            self.assertFalse(self.handler.observations)
        self.assertEqual(self.complete("literature-search", {}), EMPTY)

    def test_duplicate_start_and_competing_terminal_events(self):
        uid = self.begin("literature-rag")
        self.handler.on_chain_start({}, {}, name="cag-agent", run_id=uid)
        barrier = Barrier(8, timeout=10)

        def finish(index):
            barrier.wait()
            if index % 2:
                self.handler.on_chain_end({}, run_id=uid)
            else:
                self.handler.on_chain_error(RuntimeError(MARK), run_id=uid)

        with ThreadPoolExecutor(8) as pool:
            list(pool.map(finish, range(8)))
        self.assertEqual(len(self.backend.spans), 1)
        self.backend.spans[0].update.assert_called_once()

    def test_threaded_roots_and_children_never_exchange_data(self):
        barrier = Barrier(8, timeout=10)

        def run(index):
            root = self.begin("literature-rag")
            barrier.wait()
            child = self.begin("literature-retrieval", root)
            barrier.wait()
            pid = f"pmid:{index + 1}"
            result = {"matches": [{"references": [{"id": pid}]}]}
            self.handler.on_chain_end(result, run_id=child)
            self.handler.on_chain_end(result, run_id=root)
            return root.hex, pid

        with ThreadPoolExecutor(8) as pool:
            expected = dict(pool.map(run, range(8)))
        self.assertEqual(len(self.backend.spans), 16)
        for trace_id, pid in expected.items():
            root, child = [s for s in self.backend.spans if s.trace_id == trace_id]
            self.assertEqual(child.start["trace_context"]["parent_span_id"], root.id)
            for span in (root, child):
                self.assertEqual(span.update.call_args.kwargs["metadata"]["publication_ids"], [pid])

    def test_async_interleaving_and_cancellation(self):
        async def run(index):
            uid = self.begin("cag-agent")
            try:
                await asyncio.sleep(0)
                if index % 2:
                    raise asyncio.CancelledError(MARK)
                self.handler.on_chain_end({"route": "cag"}, run_id=uid)
            except asyncio.CancelledError as exc:
                self.handler.on_chain_error(exc, run_id=uid)
                raise

        async def batch():
            return await asyncio.gather(*(run(i) for i in range(16)), return_exceptions=True)

        results = asyncio.run(batch())
        self.assertEqual(sum(isinstance(x, asyncio.CancelledError) for x in results), 8)
        self.assertEqual(results.count(None), 8)
        self.assertEqual(len({s.trace_id for s in self.backend.spans}), 16)
        self.assertEqual(sum("level" in s.update.call_args.kwargs for s in self.backend.spans), 8)

    def test_ambient_context_not_forwarded_or_overwritten(self):
        marker = ContextVar("synthetic", default=None)
        token = marker.set(MARK)
        self.addCleanup(marker.reset, token)
        backend = Mock()
        seen = []

        def start(**kwargs):
            seen.append(marker.get())
            span = Mock()
            span.update.side_effect = lambda **kwargs: seen.append(marker.get())
            span.end.side_effect = lambda: seen.append(marker.get())
            return span

        backend.start_observation.side_effect = start
        self.handler = obs.LiteratureTrace(backend)
        self.handler.on_chain_end({}, run_id=self.begin("literature-rag"))
        self.assertEqual(seen, [None, None, None])
        self.assertEqual(marker.get(), MARK)


class ConfigurationTests(unittest.TestCase):
    def test_missing_empty_or_blank_credentials_never_start_a_client(self):
        for key in ENV:
            for value in (None, "", "  "):
                env = ENV.copy()
                if value is None:
                    del env[key]
                else:
                    env[key] = value
                with patch.dict(os.environ, env, clear=True), patch.object(obs, "client") as client:
                    self.assertEqual(obs.trace_config("cag-agent"), {"run_name": "cag-agent"})
                    client.assert_not_called()

    def test_constructor_failure_is_sanitized_and_retriable(self):
        failure = type(MARK, (OSError,), {})(MARK)
        with (
            patch.dict(os.environ, ENV),
            patch.object(obs, "client", side_effect=[failure, Recorder()]),
            self.assertLogs(obs.__name__, "WARNING") as logs,
        ):
            self.assertEqual(obs.trace_config("cag-agent"), {"run_name": "cag-agent"})
            callbacks = obs.trace_config("cag-agent")["callbacks"]
        self.assertIsInstance(callbacks[0], obs.LiteratureTrace)
        self.assertNotIn(MARK, repr(logs.output))

    def test_stage_and_instrumentation_scope_are_both_required(self):
        span = Mock()
        span.name = "literature-rag"
        with patch.object(obs, "is_langfuse_span", return_value=False) as sdk:
            self.assertFalse(obs._export_stage(span))
            sdk.return_value = True
            self.assertTrue(obs._export_stage(span))
            span.name = MARK
            self.assertFalse(obs._export_stage(span))

    def test_failed_constructor_disposes_provider_and_does_not_poison_cache(self):
        obs._client.cache_clear()
        self.addCleanup(obs._client.cache_clear)
        with (
            patch.dict(os.environ, ENV),
            patch.object(obs, "TracerProvider") as provider,
            patch.object(obs, "Langfuse", side_effect=[OSError(MARK), Recorder()]) as constructor,
            self.assertLogs(obs.__name__, "WARNING") as logs,
        ):
            self.assertNotIn("callbacks", obs.trace_config("literature-rag"))
            self.assertIn("callbacks", obs.trace_config("literature-rag"))
        self.assertNotIn(MARK, repr(logs.output))
        provider.return_value.shutdown.assert_called_once_with()
        self.assertEqual(constructor.call_count, 2)
        self.assertIs(constructor.call_args.kwargs["should_export_span"], obs._export_stage)

    def test_concurrent_configuration_shares_client_but_not_callback_state(self):
        obs._client.cache_clear()
        self.addCleanup(obs._client.cache_clear)
        barrier = Barrier(8, timeout=10)

        def build(_):
            barrier.wait()
            return obs.trace_config("literature-rag")["callbacks"][0]

        with (
            patch.dict(os.environ, ENV),
            patch.object(obs, "TracerProvider") as provider,
            patch.object(obs, "Langfuse") as constructor,
            ThreadPoolExecutor(8) as pool,
        ):
            handlers = list(pool.map(build, range(8)))
        constructor.assert_called_once()
        self.assertIs(constructor.call_args.kwargs["tracer_provider"], provider.return_value)
        self.assertEqual(len({id(handler.observations) for handler in handlers}), 8)
        self.assertTrue(all(handler.backend is constructor.return_value for handler in handlers))
