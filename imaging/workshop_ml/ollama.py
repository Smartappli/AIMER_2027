"""Bounded JSON generation on the configured local model."""

import asyncio
import json
import os

import httpx

from .guardrails import append_bounded


async def generate(payload, *, read_timeout=8):
    timeout = httpx.Timeout(8, read=read_timeout)
    # Both agents share a runner. Prefilling in smaller batches reduces CPU latency.
    options = {"num_batch": 128, **payload.get("options", {})}
    async with (
        asyncio.timeout(read_timeout + 2),
        httpx.AsyncClient(timeout=timeout, trust_env=False) as session,
    ):
        async with session.stream(
            "POST",
            os.environ["OLLAMA_URL"].rstrip("/") + "/api/generate",
            json={
                **payload,
                "options": options,
                "model": os.environ["OLLAMA_MODEL"],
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
