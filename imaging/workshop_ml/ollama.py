"""Bounded JSON generation on the configured local model."""

import asyncio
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


async def preload(url, model):
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(180, connect=5), trust_env=False
        ) as client:
            response = await client.post(
                url.rstrip("/") + "/api/generate",
                json={
                    "model": model,
                    "stream": False,
                    "keep_alive": -1,
                    "options": {"num_batch": PROMPT_BATCH},
                },
            )
            response.raise_for_status()
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        logging.getLogger(__name__).warning(
            "Ollama preload failed for %s (%s)", model, type(exc).__name__
        )


@asynccontextmanager
async def lifespan(app):
    url, model = configuration()
    if not url or not keep_loaded(model):
        yield
        return
    task = asyncio.create_task(preload(url, model))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


async def generate(payload, *, read_timeout=8):
    url, model = configuration()
    timeout = httpx.Timeout(8, read=read_timeout)
    if model.partition(":")[0] == "medgemma2":
        # Reserve the bounded generation budget for the schema-constrained selection.
        payload = {**payload, "think": False}
    if keep_loaded(model):
        payload = {**payload, "keep_alive": -1}
    # Both agents share a runner. Prefilling in smaller batches reduces CPU latency.
    options = {"num_batch": PROMPT_BATCH, **payload.get("options", {})}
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
