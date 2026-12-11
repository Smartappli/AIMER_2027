"""Bounded JSON generation on the configured local model."""

import asyncio
import hashlib
import json
import logging
import os
from contextlib import asynccontextmanager, suppress

import httpx

from .guardrails import append_bounded

DEFAULT_MODEL = "medgemma2:26b"
PROMPT_BATCH = 128


def configuration() -> tuple[str, str]:
    url = os.getenv("OLLAMA_URL", "")
    model = os.getenv("OLLAMA_MODEL") or (DEFAULT_MODEL if url else "")
    return url, model


def keep_loaded(model):
    setting = os.getenv("OLLAMA_PRELOAD")
    return setting == "1" if setting else model == DEFAULT_MODEL


def runner_options(model):
    options = {"num_batch": PROMPT_BATCH}
    if model == DEFAULT_MODEL:
        options["use_mmap"] = True
    return options


def retryable_error(exc):
    return isinstance(exc, (httpx.TransportError, TimeoutError)) or (
        isinstance(exc, httpx.HTTPStatusError) and exc.response.is_server_error
    )


async def preload(url, model):
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(180, connect=5), trust_env=False
        ) as client:
            response = await client.post(
                url.rstrip("/") + "/api/generate",
                json={
                    "model": model,
                    "prompt": "Reply with a digit.",
                    "stream": False,
                    "keep_alive": -1,
                    "options": {**runner_options(model), "num_predict": 1},
                    **({"think": False} if model.partition(":")[0] == "medgemma2" else {}),
                },
            )
            response.raise_for_status()
            return response.json().get("done") is True
    except (httpx.HTTPError, httpx.InvalidURL, ValueError, AttributeError) as exc:
        logging.getLogger(__name__).warning(
            "Ollama preload failed for %s (%s)", model, type(exc).__name__
        )
        if retryable_error(exc):
            return None  # The daemon can disappear or return 5xx while it restarts.
        return False


class ResidentModel:
    """Keep the first inference and recovery from an Ollama restart outside user requests."""

    def __init__(self, url, model):
        self.url = url.rstrip("/")
        self.model = model
        self.lock = asyncio.Lock()
        self.next_check = 0.0
        self.preload_failures = 0
        self.rankings = {}
        self.task = asyncio.create_task(self._warm())

    async def rank(self, evidence, generate, wait):
        """Share an in-flight public ranking across polls and bound work on the single runner."""
        key = hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).digest()
        now = asyncio.get_running_loop().time()
        for digest, (started, task) in list(self.rankings.items()):
            if task.done() and (
                task.cancelled() or task.exception() is not None or now - started >= 300
            ):
                del self.rankings[digest]
        if key not in self.rankings:
            if len(self.rankings) >= 8:
                oldest_done = next((k for k, (_, t) in self.rankings.items() if t.done()), None)
                if oldest_done is None:
                    return False, None
                del self.rankings[oldest_done]
            if sum(not task.done() for _, task in self.rankings.values()) >= 2:
                return False, None
            task = asyncio.create_task(generate(evidence))
            # A user can leave before the next poll. Observe errors even then.
            task.add_done_callback(lambda t: None if t.cancelled() else t.exception())
            self.rankings[key] = (now, task)
        task = self.rankings[key][1]
        done, _ = await asyncio.wait({task}, timeout=wait)
        return (True, task.result()) if done else (False, None)

    async def _warm(self):
        ready = await preload(self.url, self.model)
        self.preload_failures = self.preload_failures + 1 if ready is None else 0
        if not ready:
            self.next_check = asyncio.get_running_loop().time() + 3
        return ready

    async def status(self):
        async with self.lock:
            if not self.task.done():
                return "warming"
            now = asyncio.get_running_loop().time()
            ready = self.task.result()
            if now < self.next_check:
                if ready is None and self.preload_failures < 3:
                    return "warming"
                return "ready" if ready else "unavailable"
            if ready:
                try:
                    async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
                        reply = await client.get(self.url + "/api/ps")
                        reply.raise_for_status()
                        names = {m["name"] for m in reply.json()["models"]}
                    if self.model in names or self.model + ":latest" in names:
                        self.next_check = now + 2
                        return "ready"
                except httpx.HTTPError, httpx.InvalidURL, ValueError, TypeError, KeyError:
                    pass
            self.next_check = 0.0
            self.task = asyncio.create_task(self._warm())
            return "warming"

    async def close(self):
        self.task.cancel()
        with suppress(asyncio.CancelledError):
            await self.task
        ranking_tasks = [task for _, task in self.rankings.values()]
        for task in ranking_tasks:
            task.cancel()
        await asyncio.gather(*ranking_tasks, return_exceptions=True)


@asynccontextmanager
async def lifespan(app):
    url, model = configuration()
    if not url or not keep_loaded(model):
        yield {"resident_model": None}
        return
    resident = ResidentModel(url, model)
    try:
        yield {"resident_model": resident}
    finally:
        await resident.close()


async def generate(payload, *, read_timeout=8):
    url, model = configuration()
    timeout = httpx.Timeout(8, read=read_timeout)
    if model.partition(":")[0] == "medgemma2":
        # Reserve the bounded generation budget for the schema-constrained selection.
        payload = {**payload, "think": False}
    if keep_loaded(model):
        payload = {**payload, "keep_alive": -1}
    # Both agents share a runner. Prefilling in smaller batches reduces CPU latency.
    options = {**runner_options(model), **payload.get("options", {})}
    async with (
        asyncio.timeout(read_timeout + 2),
        httpx.AsyncClient(timeout=timeout, trust_env=False) as session,
    ):
        async with session.stream(
            "POST",
            url.rstrip("/") + "/api/generate",
            json={
                **payload,
                "options": options,
                "model": model,
                "stream": False,
            },
        ) as response:
            response.raise_for_status()
            body = bytearray()
            async for chunk in response.aiter_bytes():
                append_bounded(body, chunk, 64 * 1024)
    envelope = json.loads(body)
    output = envelope["response"]
    if not isinstance(output, str) or len(output) > 8192:
        raise ValueError("Invalid selection")
    cached = envelope.get("prompt_eval_cached_count")
    return json.loads(output), cached if type(cached) is int and cached >= 0 else None
