"""BGE-M3 passage and query embeddings from the workspace's local Ollama server."""

import hashlib
import math
from itertools import batched

import httpx
from django.conf import settings
from httpx import Client

from .workspace_ollama import local_endpoint, require_local_model

MODEL = "bge-m3:567m"
DIMENSIONS = 1024


def encode(texts: list[str], key: bytes, *, timeout: float = 20) -> list[list[float]]:
    # A signed permutation preserves cosine similarity inside each base. Qdrant
    # receives neither the original coordinates nor the key used to permute them.
    axes = sorted(
        (
            hashlib.blake2b(
                i.to_bytes(2, "big"), key=key, person=b"aimer-bge-m3", digest_size=16
            ).digest(),
            i,
        )
        for i in range(DIMENSIONS)
    )
    result: list[list[float]] = []
    if not texts:
        return result
    target, host, hostname = local_endpoint(settings.WORKSPACE_EMBEDDING_URL)
    extensions = {"sni_hostname": hostname}
    with Client(
        base_url=target,
        headers={"Host": host},
        trust_env=False,
        follow_redirects=False,
        timeout=httpx.Timeout(timeout, connect=3),
    ) as api:
        require_local_model(api.get("/api/tags", extensions=extensions), MODEL)
        for batch in batched(texts, 8):
            response = api.post(
                "/api/embed",
                json={"model": MODEL, "input": list(batch), "truncate": False},
                extensions=extensions,
            )
            response.raise_for_status()
            data = response.json()
            vectors = data["embeddings"]
            if (
                data["model"] != MODEL
                or not isinstance(vectors, list)
                or len(vectors) != len(batch)
            ):
                raise ValueError("Unexpected embedding model or batch size")
            for vector in vectors:
                if (
                    not isinstance(vector, list)
                    or len(vector) != DIMENSIONS
                    or not all(type(v) in (float, int) and math.isfinite(v) for v in vector)
                    or not any(vector)
                ):
                    raise ValueError("Invalid BGE-M3 vector")
                result.append([vector[i] if digest[-1] & 1 else -vector[i] for digest, i in axes])
    return result
