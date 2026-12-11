"""Measure multilingual routing and cold catalogue responses with a controlled Ollama transport."""

import argparse
import asyncio
import json
import math
import os
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import httpx
from starlette.testclient import TestClient

from workshop_ml import knowledge, ollama, terminology

from .reporting import commit_id, write

# Each language has a general question, a request for linked study findings and a guide question.
CASES = {
    "en": (
        "ulcers in colonoscopy images",
        "Which models for polyps with external validation and Dice?",
        "Compare Dice and IoU",
    ),
    "fr": (
        "ulcères en coloscopie",
        "Quels modèles pour les polypes avec validation externe et Dice ?",
        "Comparer Dice et IoU",
    ),
    "nl": (
        "ulcera bij coloscopie",
        "Welke modellen voor poliepen met externe validatie en Dice?",
        "Vergelijk Dice en IoU",
    ),
    "de": (
        "Ulzera bei der Koloskopie",
        "Welche Modelle für Polypen mit externer Validierung und Dice?",
        "Vergleiche Dice und IoU",
    ),
}


class GeneratorFixture:
    def __init__(self):
        self.preload_gate = threading.Event()
        self.rank_gate = threading.Event()
        self.rank_calls = 0

    async def respond(self, request):
        if request.url.host != "ollama-benchmark":
            raise ValueError("Unexpected external request in offline benchmark")
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": [{"name": ollama.DEFAULT_MODEL}]})
        if request.url.path != "/api/generate":
            raise ValueError("Unexpected Ollama endpoint")
        payload = json.loads(request.content)
        if payload["options"]["num_predict"] == 1:
            if not await asyncio.to_thread(self.preload_gate.wait, 30):
                raise TimeoutError("Benchmark preload was not released")
            return httpx.Response(200, json={"done": True})
        if "passages" in payload["format"]["properties"]:
            selection = {"passages": json.loads(payload["prompt"])["topics"]}
        else:
            self.rank_calls += 1
            if not await asyncio.to_thread(self.rank_gate.wait, 30):
                raise TimeoutError("Benchmark ranking was not released")
            selection = {"recommendations": []}
        return httpx.Response(200, json={"response": json.dumps(selection)})


def recommend(api, lang, question, *, deferred=False):
    started = time.perf_counter()
    response = api.post(
        "/recommend",
        json={
            "q": question,
            "goal": "segmentation",
            "format": "2d",
            "annotations": "masks",
            "lang": lang,
        },
        headers={"Prefer": "respond-async"} if deferred else {},
    )
    response.raise_for_status()
    return response.json(), round((time.perf_counter() - started) * 1000, 3)


def latency(samples):
    ordered = sorted(samples)
    return {
        "median_ms": statistics.median(ordered),
        "p95_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
    }


def routing(api, repeats):
    rows = []
    for _ in range(repeats):
        for lang, questions in CASES.items():
            for route, question in zip(("rag", "kag", "cag"), questions, strict=True):
                result, ms = recommend(api, lang, question)
                advice = result.get("advice") or {}
                if route == "rag":
                    evidence_ok = advice.get("status") == "insufficient_evidence" and any(
                        m["references"] for m in result["matches"]
                    )
                elif route == "kag":
                    evidence_ok = {c["model"] for c in advice.get("candidates", [])} == {
                        "unet",
                        "unetplusplus",
                    }
                else:
                    evidence_ok = {
                        p["id"] for p in (result.get("guide") or {}).get("passages", [])
                    } == {"dice", "iou"}
                rows.append(
                    {
                        "language": lang,
                        "expected": route,
                        "observed": result["route"],
                        "evidence_ok": evidence_ok,
                        "ms": ms,
                    }
                )
    return {
        "cases": rows,
        "accuracy": statistics.mean(r["expected"] == r["observed"] for r in rows),
        "evidence_accuracy": statistics.mean(r["evidence_ok"] for r in rows),
        "by_route": {
            name: latency([r["ms"] for r in rows if r["expected"] == name])
            for name in ("rag", "kag", "cag")
        },
    }


def cold(api, fixture):
    question = CASES["en"][0]
    start = time.perf_counter()
    first, first_ms = recommend(api, "en", question, deferred=True)
    papers = {ref["id"] for model in first["matches"] for ref in model["references"]}
    try:
        fixture.preload_gate.set()
        deadline = time.monotonic() + 10
        while api.get("/generation/status").json()["status"] != "ready":
            if time.monotonic() >= deadline:
                raise TimeoutError("Benchmark model did not become ready")
            time.sleep(0.02)
        with ThreadPoolExecutor(max_workers=4) as pool:
            polls = [pool.submit(recommend, api, "en", question, deferred=True) for _ in range(4)]
            pending = [future.result(timeout=15) for future in polls]
    finally:
        fixture.preload_gate.set()
        fixture.rank_gate.set()
    final, _ = recommend(api, "en", question, deferred=True)
    final_papers = {ref["id"] for model in final["matches"] for ref in model["references"]}
    return {
        "first_ms": first_ms,
        "first_status": first["generation_status"],
        "publications": len(papers),
        "concurrent_requests": len(pending),
        "pending_statuses": [p["generation_status"] for p, _ in pending],
        "poll_latency": latency([ms for _, ms in pending]),
        "ranking_calls": fixture.rank_calls,
        "final_route": final["route"],
        "final_status": final["generation_status"],
        "bibliography_preserved": bool(papers) and final_papers == papers,
        "end_to_end_ms": round((time.perf_counter() - start) * 1000, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/agent-benchmarks"))
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    # These fixtures allocate and clean up their own catalogue, vector collection and graph edition.
    from kb_fixtures import start, synthetic

    start()
    synthetic(concept_label="polyp")
    with terminology.connect() as db:
        corpus = db.execute("SELECT fingerprint FROM kb.catalog").fetchone()[0]
    protocol = {
        "revision": 1,
        "commit": commit_id(),
        "corpus": corpus,
        "generator": "controlled Ollama HTTP transport",
        "routing_repeats": args.repeats,
    }
    client = httpx.AsyncClient
    env = {
        "LITERATURE_LIVE": "0",
        "OLLAMA_URL": "http://ollama-benchmark",
        "OLLAMA_MODEL": ollama.DEFAULT_MODEL,
    }

    def run(fixture, preload, benchmark):
        with (
            patch.dict(os.environ, {**env, "OLLAMA_PRELOAD": preload}),
            patch.object(
                ollama.httpx,
                "AsyncClient",
                side_effect=lambda **kw: client(
                    transport=httpx.MockTransport(fixture.respond), **kw
                ),
            ),
            TestClient(knowledge.app) as api,
        ):
            return benchmark(api)

    warm = GeneratorFixture()
    warm.preload_gate.set()
    warm.rank_gate.set()
    routes = run(warm, "0", lambda api: routing(api, args.repeats))
    write(args.output / "routing.json", {"protocol": protocol, **routes})
    fixture = GeneratorFixture()
    result = run(fixture, "1", lambda api: cold(api, fixture))
    write(args.output / "cold.json", {"protocol": protocol, **result})
    passed = (
        routes["accuracy"] == routes["evidence_accuracy"] == 1
        and result["first_status"] == "warming"
        and result["pending_statuses"] == ["warming"] * 4
        and result["ranking_calls"] == 1
        and result["final_route"] == "rag"
        and result["final_status"] == "no_selection"
        and result["bibliography_preserved"]
    )
    summary = (
        f"### Knowledge routing and cold polling\n\n"
        f"Routing and evidence accuracy over {len(routes['cases'])} requests: {routes['accuracy']:.1%} / {routes['evidence_accuracy']:.1%}. "
        f"First bibliography: {result['first_ms']:.1f} ms. Four concurrent polls triggered {result['ranking_calls']} ranking call(s). "
        f"Controlled Ollama transport. Wall-clock timings are informational.\n"
    )
    print(summary)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(summary)
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
