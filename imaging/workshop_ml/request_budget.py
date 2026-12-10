"""Time available to optional retrieval backends during a catalogue request."""

import time
from contextvars import ContextVar

import httpx

retrieval_deadline: ContextVar[float | None] = ContextVar("retrieval_deadline", default=None)


def remaining_timeout(maximum: float) -> float:
    deadline = retrieval_deadline.get()
    if deadline is None:
        return maximum
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise httpx.TimeoutException("Optional retrieval budget exhausted")
    return min(maximum, remaining)
