"""Longitudinal, offline counting benchmark. Run with python -m benchmarks.count."""

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from PIL import Image
from safetensors.torch import load_file
from ultralytics import YOLO

from atelier_ml.counting import count, counter
from atelier_ml.tracking import experiment

from .fixtures import HERE, public_cases


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def iou(a, b):
    common = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - common
    return common / area


def metrics(report, truth, classes):
    by_class = [{"tp": 0, "fp": 0, "fn": 0, "absolute_error": 0, "bias": 0} for _ in classes]
    fields = total_error = 0
    for case, expected in zip(report["cases"], truth, strict=True):
        for plane, labels in zip(case["planes"], expected, strict=True):
            fields += 1
            total_error += abs(plane["count"] - len(labels))
            for idx, _name in enumerate(classes):
                local = by_class[idx]
                remaining = [row[1:] for row in labels if row[0] == idx]
                predicted = sorted(
                    (r for r in plane["instances"] if r["class_id"] == idx),
                    key=lambda r: -r["confidence"],
                )
                delta = len(predicted) - len(remaining)
                local["absolute_error"] += abs(delta)
                local["bias"] += delta
                for detection in predicted:
                    overlap, j = max(
                        ((iou(detection["bbox_xyxy"], box), j) for j, box in enumerate(remaining)),
                        default=(0, -1),
                    )
                    if overlap >= 0.5:
                        local["tp"] += 1
                        remaining.pop(j)
                    else:
                        local["fp"] += 1
                local["fn"] += len(remaining)
    if not fields:
        raise ValueError("The benchmark needs at least one annotated field")
    result = {}
    for name, row in zip(classes, by_class, strict=True):
        row["mae"] = row.pop("absolute_error") / fields
        row["bias"] /= fields
        result[name] = row
    tp, fp, fn = (sum(row[key] for row in by_class) for key in ("tp", "fp", "fn"))
    return {
        "fields": fields,
        "reference_instances": tp + fn,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "mae": total_error / fields,
        "macro_mae": statistics.mean(r["mae"] for r in by_class),
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "by_class": result,
    }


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


def git_commit():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip()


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
            measured = metrics(result, truth, classes)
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
        hardware = {
            "system": platform.system(),
            "arch": platform.machine(),
            "cpu": platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", "unknown"),
            "runner": os.environ.get("RUNNER_ENVIRONMENT", "local"),
            "threads": args.threads,
        }
        if sys.platform == "linux":
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    hardware["cpu"] = line.split(":", 1)[1].strip()
                    break
        return {
            "commit": os.environ.get("BENCHMARK_COMMIT") or git_commit(),
            "date": datetime.now(timezone.utc).isoformat(),
            "protocol": protocol,
            "hardware": hardware,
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
        ("recall", 0.03, -1),
        ("precision", 0.03, -1),
    ]:
        if b[name] is None:
            continue
        if a[name] is None or sign * (a[name] - b[name]) > threshold + 1e-9:
            result["regressions"].append(name)
    for name, row in a["by_class"].items():
        if row["mae"] - b["by_class"][name]["mae"] > 0.125 + 1e-9:
            result["regressions"].append(f"MAE {name}")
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
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--merge-iou", type=float, default=0.5)
    args = parser.parse_args()
    if args.repeats < 1 or args.threads < 1 or (args.manifest is not None and args.weights is None):
        parser.error(
            "Use positive repeats/threads and provide hospital weights with a private manifest"
        )
    record = evaluate(args)
    history = read(args.history) if args.history else []
    matching = next(
        (
            x
            for x in reversed(history)
            if x["protocol"] == record["protocol"] and x["commit"] != record["commit"]
        ),
        None,
    )
    anchor = read(args.baseline) if args.baseline else None
    diff = compare(record, matching or anchor)
    golden = compare(record, anchor)
    if anchor and not golden["comparable"]:
        parser.error("Reference protocol mismatch: dataset, checkpoint or parameters changed")
    write(args.output / "run.json", record)
    write(args.output / "comparison.json", {"previous": diff, "reference": golden})
    history = [
        x for x in history if (x["commit"], x["protocol"]) != (record["commit"], record["protocol"])
    ]
    write(args.output / "history.json", [*history, record])
    q = record["quality"]
    lines = [
        "### Counting benchmark",
        "",
        f"{q['fields']} fields · {q['reference_instances']} reference objects",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    for key in ("mae", "macro_mae", "precision", "recall", "fp", "fn"):
        lines.append(f"| {key} | {q[key]} |")
    lines += [
        f"| Median batch duration (ms) | {record['timing_ms']['median']:.1f} |",
        f"| p95 batch duration (ms) | {record['timing_ms']['p95']:.1f} |",
    ]
    if "latency_change_percent" in diff:
        lines.append(f"| Change in median duration | {diff['latency_change_percent']:+.1f}% |")
    failures = sorted(set(diff["regressions"] + golden["regressions"]))
    scope = (
        os.getenv("MLFLOW_BENCHMARK_EXPERIMENT") if args.manifest else "aimer/benchmark/comptage"
    )
    with experiment(scope, record["protocol"], {"git.commit": record["commit"]}) as run:
        if run:
            for key in ("mae", "macro_mae", "precision", "recall", "tp", "fp", "fn"):
                if q[key] is not None:
                    run.metric(key, q[key])
            run.metric("median_ms", record["timing_ms"]["median"])
            run.metric("p95_ms", record["timing_ms"]["p95"])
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
    comparable = [r for r in [*history, record] if r["protocol"] == record["protocol"]][-12:]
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
