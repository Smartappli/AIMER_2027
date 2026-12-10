"""Longitudinal, offline counting benchmark. Run with python -m benchmarks.count."""

import argparse
import hashlib
import json
import math
import os
import statistics
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from PIL import Image
from safetensors.torch import load_file
from ultralytics import YOLO

from workshop_ml.count_metrics import metrics
from workshop_ml.counting import count, counter
from workshop_ml.resources import ProcessResources
from workshop_ml.tracking import experiment

from .fixtures import HERE, public_cases
from .reporting import append_record, commit_id, cpu_hardware, previous, read, write


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def private_cases(path):
    spec = read(path)
    root = path.parent.resolve()
    cases, truth = [], []
    classes = spec["classes"]
    if not classes or len(set(classes)) != len(classes):
        raise ValueError("Classes must be unique")
    for record in spec["cases"]:
        image = (root / record["image"]).resolve(strict=True)
        if not image.is_relative_to(root):
            raise ValueError("Image outside the benchmark directory")
        planes = record["planes"]
        for boxes in planes:
            for label, x, y, r, b in boxes:
                if (
                    type(label) is not int
                    or not 0 <= label < len(classes)
                    or not (
                        0 <= x < r and 0 <= y < b and all(math.isfinite(v) for v in (x, y, r, b))
                    )
                ):
                    raise ValueError("Invalid reference instance")
        cases.append({"image": image})
        truth.append(planes)
    return cases, truth, classes


def evaluate(args):
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if args.manifest:
            cases, truth, classes = private_cases(args.manifest)
        else:
            cases, truth, classes = public_cases(tmp)
        dataset_hash = hashlib.sha256(json.dumps([classes, truth], separators=(",", ":")).encode())
        for case in cases:
            if args.manifest:
                dataset_hash.update(bytes.fromhex(sha(case["image"])))
            else:
                with Image.open(case["image"]) as image:
                    dataset_hash.update(str(image.size).encode())
                    dataset_hash.update(image.tobytes())
        torch.set_num_threads(args.threads)
        weights = args.weights or HERE / "phantoms.safetensors"
        if args.weights:
            model = counter(weights)
        else:
            model = YOLO(str(HERE / "tiny.yaml"))
            model.model.load_state_dict(load_file(str(weights)))
            model.model.names = dict(enumerate(classes))
            model.count_checkpoint_sha256 = sha(weights)
        if model.names != dict(enumerate(classes)):
            raise ValueError("Class order must match the checkpoint")
        model.to("cpu")

        def run():
            return count(
                cases,
                model,
                tmp / "results.json",
                lambda *_: None,
                args.tile,
                args.overlap,
                args.confidence,
                args.merge_iou,
            )

        run()  # model loading and warm-up are excluded from measured passes
        durations = []
        accuracy = None
        for _ in range(args.repeats):
            start = time.perf_counter()
            result = run()
            durations.append((time.perf_counter() - start) * 1000)
            measured = metrics(result, truth, classes, localization=args.localization)
            if accuracy is not None and accuracy != measured:
                raise RuntimeError("Predictions changed between repeated runs")
            accuracy = measured
        protocol = {
            "revision": 1,
            "dataset": dataset_hash.hexdigest(),
            "weights": sha(weights),
            "tile": args.tile,
            "overlap": args.overlap,
            "confidence": args.confidence,
            "merge_iou": args.merge_iou,
            "matching_iou": 0.5,
            "device": "cpu",
        }
        if args.localization:
            protocol["localization_iou"] = [0.5, 0.75]
        return {
            "commit": commit_id(),
            "date": datetime.now(timezone.utc).isoformat(),
            "protocol": protocol,
            "hardware": cpu_hardware(args.threads),
            "versions": {
                k: version(k) for k in ("torch", "torchvision", "ultralytics", "numpy", "pillow")
            },
            "quality": accuracy,
            "timing_ms": {
                "unit": "full dataset",
                "repeats": len(durations),
                "median": statistics.median(durations),
                "p95": sorted(durations)[math.ceil(0.95 * len(durations)) - 1],
                "samples": durations,
            },
        }


def compare(current, baseline):
    result = {"comparable": False, "regressions": []}
    if not baseline or current["protocol"] != baseline["protocol"]:
        return result
    result["comparable"] = True
    a, b = current["quality"], baseline["quality"]
    for name, threshold, sign in [
        ("mae", 0.125, 1),
        ("macro_mae", 0.125, 1),
        ("rmse", 0.125, 1),
        ("exact_count_rate", 0.125, -1),
        ("recall", 0.03, -1),
        ("precision", 0.03, -1),
        ("precision_iou75", 0.05, -1),
        ("recall_iou75", 0.05, -1),
        ("mean_matched_iou50", 0.03, -1),
        ("mean_center_error_px", 0.5, 1),
    ]:
        if b.get(name) is None:
            continue
        if a[name] is None or sign * (a[name] - b[name]) > threshold + 1e-9:
            result["regressions"].append(name)
    for name, row in a["by_class"].items():
        if row["mae"] - b["by_class"][name]["mae"] > 0.125 + 1e-9:
            result["regressions"].append(f"MAE {name}")
    for group, row in b.get("count_by_density", {}).items():
        if a["count_by_density"][group]["mae"] - row["mae"] > 0.5 + 1e-9:
            result["regressions"].append(f"MAE density {group}")
    if current["hardware"] == baseline.get("hardware") and baseline.get("timing_ms"):
        result["latency_change_percent"] = 100 * (
            current["timing_ms"]["median"] / baseline["timing_ms"]["median"] - 1
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", type=Path, default=Path("reports/benchmark"))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--tile", type=int, default=128)
    parser.add_argument("--overlap", type=int, default=32)
    parser.add_argument(
        "--localization",
        action="store_true",
        help="Score box overlap, center error and counts by density",
    )
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--merge-iou", type=float, default=0.5)
    args = parser.parse_args()
    if args.repeats < 1 or args.threads < 1 or (args.manifest is not None and args.weights is None):
        parser.error(
            "Use positive repeats/threads and provide hospital weights with a private manifest"
        )
    with ProcessResources() as usage:
        record = evaluate(args)
        record["resources"] = usage.snapshot()
    record["timing_ms"]["fields_per_second"] = (
        1000 * record["quality"]["fields"] / record["timing_ms"]["median"]
    )
    history = read(args.history) if args.history else []
    matching = previous(history, record)
    anchor = read(args.baseline) if args.baseline else None
    diff = compare(record, matching or anchor)
    golden = compare(record, anchor)
    if anchor and not golden["comparable"]:
        parser.error("Reference protocol mismatch: dataset, checkpoint or parameters changed")
    write(args.output / "run.json", record)
    write(args.output / "comparison.json", {"previous": diff, "reference": golden})
    history = append_record(history, record)
    write(args.output / "history.json", history)
    q = record["quality"]
    lines = [
        "### Tiled counting and object localization"
        if args.localization
        else "### Counting benchmark",
        "",
        f"{q['fields']} fields · {q['reference_instances']} reference objects",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key in ("mae", "macro_mae", "rmse", "exact_count_rate", "precision", "recall", "fp", "fn"):
        lines.append(f"| {key} | {q[key]} |")
    if args.localization:
        for key in (
            "precision_iou75",
            "recall_iou75",
            "mean_matched_iou50",
            "mean_center_error_px",
        ):
            lines.append(f"| {key} | {q[key]} |")
        for group, row in q["count_by_density"].items():
            lines.append(f"| count MAE ({group} reference objects) | {row['mae']} |")
    lines += [
        f"| Median batch duration (ms) | {record['timing_ms']['median']:.1f} |",
        f"| p95 batch duration (ms) | {record['timing_ms']['p95']:.1f} |",
    ]
    if "latency_change_percent" in diff:
        lines.append(f"| Change in median duration | {diff['latency_change_percent']:+.1f}% |")
    lines.append(f"| Fields per second | {record['timing_ms']['fields_per_second']:.2f} |")
    lines.extend(f"| {key} | {value} |" for key, value in record["resources"].items())
    failures = sorted(set(diff["regressions"] + golden["regressions"]))
    scope = (
        os.getenv("MLFLOW_BENCHMARK_EXPERIMENT") if args.manifest else "aimer/benchmark/comptage"
    )
    with experiment(scope, record["protocol"], {"git.commit": record["commit"]}) as run:
        if run:
            for key in (
                "mae",
                "macro_mae",
                "rmse",
                "exact_count_rate",
                "precision",
                "recall",
                "tp",
                "fp",
                "fn",
            ):
                if q[key] is not None:
                    run.metric(key, q[key])
            run.metric("median_ms", record["timing_ms"]["median"])
            run.metric("p95_ms", record["timing_ms"]["p95"])
            run.metric("fields_per_second", record["timing_ms"]["fields_per_second"])
            for key, value in record["resources"].items():
                run.metric(key, value)
            run.metric("regressions", len(failures))
    lines += [
        "",
        "Regressions detected · " + ", ".join(failures)
        if failures
        else (
            "Regression thresholds passed."
            if diff["comparable"]
            else "First measurement for this protocol."
        ),
    ]
    comparable = [r for r in history if r["protocol"] == record["protocol"]][-12:]
    lines += ["", "| UTC date | Commit | MAE | FP | FN |", "| --- | --- | ---: | ---: | ---: |"]
    for point in comparable:
        score = point["quality"]
        lines.append(
            f"| {point['date'][:10]} | {point['commit'][:10]} | {score['mae']:.3f} | {score['fp']} | {score['fn']} |"
        )
    summary = "\n".join(lines) + "\n"
    (args.output / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    if target := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(summary)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
