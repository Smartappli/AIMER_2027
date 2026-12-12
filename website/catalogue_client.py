"""HTTP contract for public catalogue recommendations and their continuation."""

from dataclasses import dataclass

from django.conf import settings
from httpx import AsyncClient, HTTPStatusError, RequestError


class CatalogueError(Exception):
    def __init__(self, status_code: int):
        super().__init__(status_code)
        self.status_code = status_code


@dataclass(frozen=True)
class Recommendation:
    answer: dict | None
    pending: bool


def _recommendation(answer, *, resumed):
    if not isinstance(answer, dict) or (resumed and "generation_status" not in answer):
        raise CatalogueError(502)
    synthesis = answer.get("pdf_synthesis", {})
    if not isinstance(synthesis, dict):
        raise CatalogueError(502)
    statuses = (
        answer.get("generation_status", ""),
        answer.get("cag_status", ""),
        synthesis.get("status", ""),
    )
    if not all(isinstance(status, str) for status in statuses):
        raise CatalogueError(502)
    return Recommendation(answer, pending="warming" in statuses)


async def recommend(params, *, resume=False) -> Recommendation:
    try:
        async with AsyncClient(timeout=45, trust_env=False) as session:
            if resume:
                state = await session.get(f"{settings.KNOWLEDGE_URL}/generation/status", timeout=3)
                state.raise_for_status()
                readiness = state.json()
                if not isinstance(readiness, dict):
                    raise CatalogueError(502)
                status = readiness.get("status")
                if status == "warming":
                    return Recommendation(None, pending=True)
                if status != "ready":
                    raise CatalogueError(503)
            reply = await session.post(
                f"{settings.KNOWLEDGE_URL}/recommend",
                json=params,
                headers={"Prefer": "respond-async"},
            )
            reply.raise_for_status()
            return _recommendation(reply.json(), resumed=resume)
    except HTTPStatusError as failure:
        raise CatalogueError(503 if failure.response.is_server_error else 502) from failure
    except RequestError as failure:
        raise CatalogueError(503) from failure
    except (ValueError, RecursionError) as failure:
        raise CatalogueError(502) from failure
