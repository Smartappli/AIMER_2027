"""Reproduce the four table-based labs with public, attributed UCI subsets."""

import csv
import hashlib
import json
from statistics import mean

import numpy as np

from benchmarks.practical_sources import DATA
from workshop_ml.input_profile import partition_counts, shared_counts
from workshop_ml.mask_metrics import RESAMPLES, SEED, percentile_interval, resampled_means
from workshop_ml.site_performance import matching_protocol
from workshop_ml.vectors import Projection


def table(name):
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def subjects():
    """Split just the teaching subset. The original UCI train/test assignment is untouched."""
    rows = table("activities")
    groups = ("train", "test")
    runs = {}
    for first in groups:
        for second in groups:
            targets = {("3", "4"): first, ("5", "4"): second}
            assignment = [
                targets.get(
                    (r["subject"], r["activity"]), "train" if r["subject"] in ("1", "3") else "test"
                )
                for r in rows
            ]
            people = {}
            counts = {}
            for group in groups:
                cases = [
                    {"patient": r["subject"]}
                    for r, role in zip(rows, assignment, strict=True)
                    if role == group
                ]
                people[group], counts[group] = partition_counts(cases)
            runs[f"{first}/{second}"] = {
                "roles": assignment,
                "train": counts["train"]["cases"],
                "test": counts["test"]["cases"],
                "shared": shared_counts(people)["train_test"],
            }
    return {"rows": rows, "runs": runs}


def bootstrap():
    lengths = [int(r["length_mm"]) for r in table("petals")]
    runs = {}
    for size in (5, 10, 20, 50):
        sample = lengths[:size]
        low, high = percentile_interval(resampled_means(sample))
        runs[str(size)] = {
            "mean": round(mean(sample), 5),
            "low": round(low, 5),
            "high": round(high, 5),
            "width": round(high - low, 5),
        }
    return {"seed": SEED, "resamples": RESAMPLES, "values": lengths, "runs": runs}


def identifier(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


def protocol():
    """A fixed binary rule stands in for a checkpoint. Only its declarations are checked."""
    rows = table("wine")
    runs = {}
    for threshold in (1.5, 2):
        for factor in (1, 2):
            settings = {
                "checkpoint_sha256": identifier({"feature": "flavanoids", "below": threshold}),
                "protocol_sha256": identifier(
                    {"factor": factor, "target": "3", "metric": "accuracy"}
                ),
            }
            correct = sum(
                (float(r["flavanoids"]) * factor < threshold) == (r["class"] == "3") for r in rows
            )
            runs[f"{threshold}/{factor}"] = {**settings, "correct": correct}
    reference = runs["2/1"]
    for row in runs.values():
        row["match"] = matching_protocol(reference, row)
    return {"size": len(rows), "reference": "2/1", "runs": runs}


def search():
    """Rank public trait lists locally with the catalogue's document projection."""
    corpus = {r["animal"]: r["traits"] for r in table("animals")}
    projection = Projection.fit(list(corpus.values()))

    def unit(text):
        vector = np.array(projection.vector(text))
        return vector / np.linalg.norm(vector)

    vectors = {animal: unit(text) for animal, text in corpus.items()}
    runs = {}
    for query in (
        "fins aquatic",
        "feathers airborne",
        "feathers aquatic",
        "feathers aquatic predator",
    ):
        term = unit(query)
        scores = [
            {"animal": name, "cosine": round(float(term @ vector), 3) or 0.0}
            for name, vector in vectors.items()
        ]
        runs[query] = sorted(scores, key=lambda row: (-row["cosine"], row["animal"]))
    return {"traits": corpus, "runs": runs}
