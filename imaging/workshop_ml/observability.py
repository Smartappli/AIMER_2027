"""LangChain callbacks exporting only public citation IDs and pipeline timings."""

import logging
import os
import re
from contextvars import Context
from functools import lru_cache
from threading import Lock
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse
from langfuse.span_filter import is_langfuse_span
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider

from .literature import LABELS

PROVIDER_STAGES = {f"{source}-retrieval-agent" for source in LABELS}

STAGES = {
    "literature-rag": "chain",
    "literature-search": "chain",
    "literature-retrieval": "retriever",
    "literature-synthesis": "chain",
    "local-generation": "generation",
    "catalogue-agent": "retriever",
    **dict.fromkeys(PROVIDER_STAGES, "retriever"),
    "evidence-audit-agent": "chain",
    "kag-agent": "chain",
    "cag-agent": "generation",
}
PUBLICATION_ID = re.compile(r"(?:[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}|pmid:[1-9][0-9]{0,8})")
SOURCE_STATES = {"ok", "busy", "local_only", "unavailable"}
ALLOWED = {
    "route": {"rag", "kag", "cag"},
    "cag_status": {"disabled", "unavailable", "no_selection", "warming"},
    "vector_status": {"ready", "not_requested", "unavailable"},
    "generation_status": {
        "applied",
        "disabled",
        "not_requested",
        "no_selection",
        "unavailable",
        "warming",
    },
}
_LOG = logging.getLogger(__name__)
_CLIENT_LOCK = Lock()


def _export_stage(span):
    return is_langfuse_span(span) and span.name in STAGES


@lru_cache(maxsize=1)
def _client(base, public_key, secret_key):
    # Avoid the process-wide exporters and environment-supplied resource attributes.
    provider = TracerProvider(resource=Resource({"service.name": "aimer-knowledge"}))
    try:
        return Langfuse(
            base_url=base,
            public_key=public_key,
            secret_key=secret_key,
            tracer_provider=provider,
            should_export_span=_export_stage,
        )
    except Exception:
        provider.shutdown()
        raise


def client(base, public_key, secret_key):
    # lru_cache alone can run the constructor twice on simultaneous first requests.
    with _CLIENT_LOCK:
        return _client(base, public_key, secret_key)


def _records(value):
    if type(value) in (list, tuple):
        return (item for item in value if type(item) is dict)
    return ()


def _metadata(stage, outputs):
    output = outputs if type(outputs) is dict and stage != "local-generation" else {}
    # Advice and generation payloads are not catalogue results.
    if stage == "kag-agent":
        output = {}
    if stage == "cag-agent":
        output = {key: output.get(key) for key in ("route", "generation_status", "vector_status")}
    rows = [] if stage in PROVIDER_STAGES else list(_records(output.get("matches")))
    ids = {
        pid
        for row in rows
        for ref in _records(row.get("references"))
        if type(pid := ref.get("id")) is str and PUBLICATION_ID.fullmatch(pid)
    }
    sources = (output,) if stage in PROVIDER_STAGES else _records(output.get("literature"))
    discovery = {}
    for item in sources:
        source, status, papers = item.get("source"), item.get("status"), item.get("publications")
        if (
            type(source) is str
            and source in LABELS
            and (stage not in PROVIDER_STAGES or stage == f"{source}-retrieval-agent")
            and type(status) is str
            and status in SOURCE_STATES
            and type(papers) in (tuple, list)
        ):
            discovery[source] = {"status": status, "count": len(papers)}
    return {
        "matches": len(rows),
        "publication_ids": sorted(ids)[:40],
        "literature_sources": discovery,
        **{
            key: value
            for key, allowed in ALLOWED.items()
            if stage not in PROVIDER_STAGES
            and type(value := output.get(key)) is str
            and value in allowed
        },
    }


class LiteratureTrace(BaseCallbackHandler):
    run_inline = True

    def __init__(self, backend):
        self.backend = backend
        self.observations = {}
        self._lock = Lock()

    def on_chain_start(
        self, serialized, inputs, *, run_id, parent_run_id=None, name=None, **kwargs
    ):
        if type(name) is not str or name not in STAGES:
            return
        if not isinstance(run_id, UUID) or not run_id.int:
            return
        try:
            with self._lock:
                if run_id in self.observations:
                    return
                parent = self.observations.get(parent_run_id)
                trace = (
                    {"trace_id": parent[1].trace_id, "parent_span_id": parent[1].id}
                    if parent
                    else {"trace_id": run_id.hex}
                )
                # Only the explicit LangChain parent crosses into the SDK.
                span = Context().run(
                    self.backend.start_observation,
                    trace_context=trace,
                    name=name,
                    as_type=STAGES[name],
                )
                if span is not None:
                    self.observations[run_id] = (name, span)
        except Exception:
            _LOG.warning("Langfuse observation start failed")

    def _finish(self, run_id, outputs=None, *, failed=False):
        if not isinstance(run_id, UUID):
            return
        with self._lock:
            entry = self.observations.pop(run_id, None)
        if entry is None:
            return
        stage, span = entry
        try:
            if failed:
                span.update(level="ERROR", status_message="pipeline_error")
            else:
                span.update(metadata=_metadata(stage, outputs))
        except Exception:
            _LOG.warning("Langfuse observation update failed")
        finally:
            try:
                span.end()
            except Exception:
                _LOG.warning("Langfuse observation end failed")

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        Context().run(self._finish, run_id, outputs)

    def on_chain_error(self, error, *, run_id, **kwargs):
        Context().run(self._finish, run_id, failed=True)


def trace_config(name):
    config = {"run_name": name}
    keys = [
        os.getenv(key, "").strip()
        for key in ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
    ]
    if all(keys):
        try:
            config["callbacks"] = [LiteratureTrace(client(*keys))]
        except Exception:
            _LOG.warning("Langfuse unavailable")
    return config
