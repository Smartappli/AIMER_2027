"""Local latent semantic indexing over public papers. Qdrant stores document vectors."""

import io
import math
import os
import re
from collections import Counter

import httpx
import numpy as np

from .request_budget import remaining_timeout

STOP = frozenset(
    "a an and are as at be by for from in is it of on or that the this to we with".split()
)


def tokens(text):
    return [t for t in re.findall(r"[^\W_]+", text.casefold()) if t not in STOP and len(t) > 1]


class Projection:
    def __init__(self, terms, weights, basis):
        self.terms = list(terms)
        self.positions = {term: i for i, term in enumerate(self.terms)}
        self.weights = weights
        self.basis = basis

    @classmethod
    def fit(cls, texts):
        counts = [Counter(tokens(text)) for text in texts]
        frequency = Counter(term for row in counts for term in row)
        terms = sorted(frequency)
        weights = np.array(
            [1 + math.log((1 + len(counts)) / (1 + frequency[t])) for t in terms], dtype="f"
        )
        model = cls(terms, weights, None)
        matrix = np.stack([model.features(row) for row in counts])
        # Solve the smaller document Gram matrix. Corpus-specific vectors and queries
        # share a basis, including variants where the literal words differ.
        values, axes = np.linalg.eigh(matrix @ matrix.T)
        keep = np.flatnonzero(values > 1e-5)[-64:]
        if not len(keep):
            raise ValueError("No indexable scientific text")
        model.basis = (matrix.T @ axes[:, keep]) / np.sqrt(values[keep])
        return model

    def features(self, counts):
        row = np.zeros(len(self.terms), dtype="f")
        for term, count in counts.items():
            pos = self.positions.get(term)
            if pos is not None:
                row[pos] = (1 + math.log(count)) * self.weights[pos]
        return row / (np.linalg.norm(row) or 1)

    def vector(self, text):
        v = self.features(Counter(tokens(text))) @ self.basis
        return v.tolist() if np.linalg.norm(v) > 1e-6 else []

    def dump(self):
        buffer = io.BytesIO()
        np.savez_compressed(buffer, terms=self.terms, weights=self.weights, basis=self.basis)
        return buffer.getvalue()

    @classmethod
    def load(cls, data):
        with np.load(io.BytesIO(data), allow_pickle=False) as archive:
            return cls(archive["terms"].tolist(), archive["weights"], archive["basis"])


def client():
    return httpx.Client(
        base_url=os.environ["QDRANT_URL"].rstrip("/"),
        headers={"api-key": os.environ["QDRANT_API_KEY"]},
        trust_env=False,
        timeout=remaining_timeout(12),
    )


def index(api, collection, projection, records):
    base = f"/collections/{collection}"
    api.put(
        base, json={"vectors": {"size": projection.basis.shape[1], "distance": "Cosine"}}
    ).raise_for_status()
    for start in range(0, len(records), 64):
        points = [
            {"id": str(uid), "vector": projection.vector(text)}
            for uid, text in records[start : start + 64]
        ]
        api.put(
            base + "/points", params={"wait": "true"}, json={"points": points}
        ).raise_for_status()
    if size(api, collection) != len(records):
        raise RuntimeError("Incomplete Qdrant paper index")


def size(api, collection):
    response = api.post(f"/collections/{collection}/points/count", json={"exact": True})
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()["result"]["count"]


def nearest(api, collection, vector, limit, *, offset=0):
    if not vector:
        return []
    result = api.post(
        f"/collections/{collection}/points/query",
        json={
            "query": vector,
            "limit": limit,
            **({"offset": offset} if offset else {}),
            "score_threshold": 0.28,
            "with_payload": False,
        },
    )
    result.raise_for_status()
    return [row["id"] for row in result.json()["result"]["points"]]
