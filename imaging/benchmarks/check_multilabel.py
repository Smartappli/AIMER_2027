"""Recompute the comparison from run.json without model weights or ML libraries."""

import argparse
import csv
import hashlib
import math
import statistics
from pathlib import Path

from PIL import Image

from .multilabel import BINS, LABELS, THRESHOLD, dataset, scores
from .reporting import read
from .vision_multilabel import MODELS, compare


def verify(record):
    protocol = record["protocol"]
    if (
        (protocol["name"], protocol["revision"], protocol["threshold"], protocol["ece_bins"])
        != ("vision-multilabel", 1, THRESHOLD, BINS)
        or tuple(protocol["labels"]) != LABELS
        or tuple(protocol["models"]) != MODELS
    ):
        raise ValueError("Incompatible scoring protocol")
    splits, fingerprints = dataset(protocol["train_per_state"], protocol["test_per_state"])
    truth = splits["test"][1]
    if fingerprints != protocol["data"] or truth.tolist() != record["test_truth"]:
        raise ValueError("Synthetic fields or labels changed")
    for row in record["runs"]:
        if scores(truth, row["probabilities"]) != row["quality"]:
            raise ValueError("Quality does not match scores")
        timing = row["inference"]
        samples = timing["samples_ms"]
        if len(samples) != protocol["repeats"] or not all(
            math.isfinite(x) and x > 0 for x in samples
        ):
            raise ValueError("Invalid latency samples")
        if (
            timing["median_ms"] != statistics.median(samples)
            or timing["p95_ms"] != sorted(samples)[math.ceil(len(samples) * 0.95) - 1]
        ):
            raise ValueError("Inconsistent latency summary")
        if len(row["epoch_bce"]) != protocol["epochs"] or not all(
            math.isfinite(x) and x >= 0 for x in row["epoch_bce"]
        ):
            raise ValueError("Invalid loss trace")
        if not all(
            math.isfinite(row[k]) and row[k] > 0
            for k in ("peak_rss_mib", "train_seconds", "state_mib", "parameters")
        ):
            raise ValueError("Invalid resource measurement")
    if compare(record["runs"], protocol["seeds"], fingerprints) != record["comparison"]:
        raise ValueError("Inconsistent comparison")
    return splits


def export_fields(splits, output):
    output.mkdir(parents=True, exist_ok=False)
    with (output / "labels.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["split", "file", *LABELS, "rgb_sha256"])
        for split, (images, targets) in splits.items():
            (output / split).mkdir()
            for index, (image, target) in enumerate(zip(images, targets, strict=True)):
                path = f"{split}/{index:04}.png"
                Image.fromarray(image).save(output / path)
                writer.writerow([split, path, *target, hashlib.sha256(image.tobytes()).hexdigest()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--export", type=Path, help="New directory for all PNGs and labels.csv")
    args = parser.parse_args()
    record = read(args.report)
    splits = verify(record)
    if args.export:
        export_fields(splits, args.export)
    print(f"Verified {len(record['runs'])} runs and {len(record['test_truth'])} test fields")


if __name__ == "__main__":
    main()
