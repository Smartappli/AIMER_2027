"""Paired CPU benchmark. Invoke with python -m benchmarks.vision_multilabel."""

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from .multilabel import BINS, LABELS, SIZE, STATES, THRESHOLD, dataset
from .reporting import commit_id, cpu_hardware, read, write

MODELS = ("yolo26n-cls", "resnet18")
QUALITY = (
    "mAP",
    "macro_f1",
    "macro_sensitivity",
    "macro_specificity",
    "macro_brier",
    "macro_ece",
    "exact_match",
    "both_recall",
    "empty_fpr",
)
RESOURCES = ("peak_rss_mib", "state_mib", "train_seconds")
RECIPE = dict(
    train_per_state=48, test_per_state=32, epochs=5, batch=6, lr=0.0003, warmup=8, repeats=128
)
REQUIRED = {
    "ultralytics": "8.4.260",
    "ultralytics-platform": "0.2.27",
    "ultralytics-thop": "2.2.7",
    "torch": "2.16.0",
    "torchvision": "0.29.2",
    "timm": "1.0.32",
}


def versions():
    installed = {name: version(name) for name in (*REQUIRED, "numpy", "pillow", "psutil")}
    for package, expected in REQUIRED.items():
        local = "+cpu" if package in ("torch", "torchvision") and sys.platform != "darwin" else ""
        if installed[package] != expected + local:
            raise RuntimeError(f"Expected {package}=={expected}{local}, got {installed[package]}")
    if platform.python_version() != "3.15.2":
        raise RuntimeError("Use the imaging environment with Python 3.15.2")
    return {"python": platform.python_version(), **installed}


def launch(name, seed, recipe):
    with TemporaryDirectory() as temp:
        path = Path(temp) / "result.json"
        env = dict(
            os.environ,
            YOLO_OFFLINE="true",
            YOLO_AUTOINSTALL="false",
            HF_HUB_OFFLINE="1",
            YOLO_CONFIG_DIR=temp,
            MPLCONFIGDIR=temp,
            PYTHONHASHSEED="0",
            OMP_NUM_THREADS="1",
            MKL_NUM_THREADS="1",
            OPENBLAS_NUM_THREADS="1",
        )
        subprocess.run(
            [sys.executable, "-m", "benchmarks.multilabel_worker", str(path)],
            input=json.dumps(dict(name=name, seed=seed, recipe=recipe)),
            text=True,
            env=env,
            check=True,
            cwd=Path(__file__).resolve().parents[1],
        )
        return read(path)


def values(row):
    return {
        **{k: row["quality"][k] for k in QUALITY},
        **{k: row[k] for k in RESOURCES},
        **{k: row["inference"][k] for k in ("median_ms", "p95_ms")},
    }


def compare(runs, seeds, fingerprints):
    index = {(row["seed"], row["model"]): row for row in runs}
    if len(index) != len(runs) or set(index) != {(s, m) for s in seeds for m in MODELS}:
        raise ValueError("Missing or repeated model/seed")
    rows = []
    for seed in seeds:
        a, b = (index[seed, model] for model in MODELS)
        if any(r["data"] != fingerprints for r in (a, b)) or a["order_sha256"] != b["order_sha256"]:
            raise ValueError("Unpaired data or batch schedule")
        rows.append((values(a), values(b)))

    def aggregate(samples):
        return {
            "mean": statistics.mean(samples),
            "sd": statistics.stdev(samples) if len(samples) > 1 else None,
        }

    result = {}
    for key in rows[0][0]:
        left, right = zip(*[(a[key], b[key]) for a, b in rows], strict=True)
        result[key] = {
            MODELS[0]: aggregate(left),
            MODELS[1]: aggregate(right),
            "delta_yolo_minus_resnet": aggregate([a - b for a, b in zip(left, right, strict=True)]),
        }
    return result


def summary(record):
    protocol = record["protocol"]
    lines = [
        "## AIMER · Classification multi-label sur images synthétiques",
        "",
        f"CPU, un fil, {protocol['data']['train']['cases']} images d’entraînement et "
        f"{protocol['data']['test']['cases']} de test. Graines {protocol['seeds']}.",
        "Moyenne ± écart-type entre initialisations. Δ = YOLO − ResNet.",
        "Les erreurs, les durées et la mémoire se minimisent.",
        "",
        "| Indicateur | YOLO26n-cls | ResNet18 | Δ apparié |",
        "|---|---:|---:|---:|",
    ]
    for key, stats in record["comparison"].items():
        cells = [
            f"{s['mean']:.5f}" + (f" ± {s['sd']:.5f}" if s["sd"] is not None else "")
            for s in stats.values()
        ]
        lines.append("| " + " | ".join([key, *cells]) + " |")
    return "\n".join(lines) + "\n"


def evaluate(recipe, seeds):
    runtime = versions()
    splits, fingerprints = dataset(recipe["train_per_state"], recipe["test_per_state"])
    root = Path(__file__).resolve().parent
    files = [
        root / f"{stem}.py"
        for stem in (
            "vision_multilabel",
            "multilabel_worker",
            "multilabel",
            "fixtures",
            "reporting",
        )
    ]
    files.append(root.parent / "uv.lock")
    record = {
        "commit": commit_id(),
        "date": datetime.now(timezone.utc).isoformat(),
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "versions": runtime,
        "hardware": cpu_hardware(1),
        "protocol": dict(
            name="vision-multilabel",
            revision=1,
            models=MODELS,
            labels=LABELS,
            states=STATES,
            data=fingerprints,
            seeds=seeds,
            image_size=SIZE,
            threshold=THRESHOLD,
            ece_bins=BINS,
            optimizer="AdamW",
            weight_decay=0.01,
            loss="BCEWithLogitsLoss",
            pretrained=False,
            inference_batch=1,
            **recipe,
        ),
        "test_truth": splits["test"][1].tolist(),
    }
    runs = []
    for i, seed in enumerate(seeds):
        for model in MODELS[:: 1 if i % 2 == 0 else -1]:
            print(f"Running {model}, seed {seed}", flush=True)
            runs.append(launch(model, seed, recipe))
    record["runs"] = runs
    record["comparison"] = compare(runs, seeds, fingerprints)
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/vision-multilabel"))
    parser.add_argument("--seeds", nargs="+", type=int, default=[41, 42, 43])
    parser.add_argument("--smoke", action="store_true", help="One short pair for integration only")
    parser.add_argument("--repeats", type=int)
    args = parser.parse_args(argv)
    if len(set(args.seeds)) != len(args.seeds) or not all(0 <= s < 2**32 for s in args.seeds):
        parser.error("Use distinct unsigned 32-bit seeds")
    recipe = RECIPE.copy()
    if args.smoke:
        recipe.update(train_per_state=3, test_per_state=2, epochs=1, warmup=2, repeats=4)
        args.seeds = args.seeds[:1]
    if args.repeats is not None:
        if args.repeats < 1:
            parser.error("--repeats must be positive")
        recipe["repeats"] = args.repeats
    if args.output.exists():
        parser.error("Choose a new report directory to preserve previous runs")
    record = evaluate(recipe, args.seeds)
    record["protocol"]["smoke"] = args.smoke
    report = summary(record)
    args.output.mkdir(parents=True, exist_ok=False)
    write(args.output / "run.json", record)
    (args.output / "summary.md").write_text(report, encoding="utf-8")
    print(report)
    if target := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(report)


if __name__ == "__main__":
    main()
