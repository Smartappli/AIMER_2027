"""LangChain callbacks exporting only public citation IDs and pipeline timings."""

import logging
import os
import re
from functools import lru_cache

from langchain_core.callbacks import BaseCallbackHandler
from langfuse import Langfuse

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
PUBLICATION_ID = re.compile(r"(?:\d{4}\.\d{4,5}|pmid:\d+)")


@lru_cache(maxsize=1)
def client(base, public_key, secret_key):
    return Langfuse(base_url=base, public_key=public_key, secret_key=secret_key)


class LiteratureTrace(BaseCallbackHandler):
    run_inline = True

    def __init__(self, backend):
        self.backend = backend
        self.observations = {}
        self.names = {}

    def on_chain_start(
        self, serialized, inputs, *, run_id, parent_run_id=None, name=None, **kwargs
    ):
        if name not in STAGES:
            return
        parent = self.observations.get(parent_run_id)
        trace = (
            {"trace_id": parent.trace_id, "parent_span_id": parent.id}
            if parent
            else {"trace_id": run_id.hex}
        )
        self.names[run_id] = name
        self.observations[run_id] = self.backend.start_observation(
            trace_context=trace,
            name=name,
            as_type=STAGES[name],
        )

    def on_chain_end(self, outputs, *, run_id, **kwargs):
        span = self.observations.pop(run_id, None)
        if span is not None:
            stage = self.names.pop(run_id)
            output = outputs if isinstance(outputs, dict) and stage != "local-generation" else {}
            rows = output.get("matches", [])
            ids = sorted(
                {
                    ref["id"]
                    for row in rows
                    for ref in row["references"]
                    if PUBLICATION_ID.fullmatch(ref.get("id", ""))
                }
            )
            sources = output.get("literature", [])
            if stage in PROVIDER_STAGES:
                sources = [output]
            discovery = {
                s["source"]: {"status": s["status"], "count": len(s["publications"])}
                for s in sources
                if s.get("source") in LABELS
                and s.get("status") in {"ok", "busy", "local_only", "unavailable"}
            }
            span.update(
                metadata={
                    "matches": len(rows),
                    "publication_ids": ids[:40],
                    "literature_sources": discovery,
                    **{
                        key: output[key]
                        for key, allowed in (
                            ("route", {"rag", "kag", "cag"}),
                            ("cag_status", {"disabled", "unavailable", "no_selection", "warming"}),
                            ("vector_status", {"ready", "not_requested", "unavailable"}),
                            (
                                "generation_status",
                                {
                                    "applied",
                                    "disabled",
                                    "not_requested",
                                    "no_selection",
                                    "unavailable",
                                    "warming",
                                },
                            ),
                        )
                        if output.get(key) in allowed
                    },
                }
            )
            span.end()

    def on_chain_error(self, error, *, run_id, **kwargs):
        span = self.observations.pop(run_id, None)
        if span is not None:
            self.names.pop(run_id, None)
            span.update(level="ERROR", status_message=type(error).__name__)
            span.end()


def trace_config(name):
    config = {"run_name": name}
    keys = [
        os.getenv(key)
        for key in ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
    ]
    if all(keys):
        try:
            config["callbacks"] = [LiteratureTrace(client(*keys))]
        except Exception as exc:
            logging.getLogger(__name__).warning("Langfuse unavailable (%s)", type(exc).__name__)
    return config
