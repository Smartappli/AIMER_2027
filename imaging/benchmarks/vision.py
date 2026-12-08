"""Offline CPU regression benchmark for binary masks and whole-image classification."""

import argparse
import hashlib
import math
import os
import statistics
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import timm
import torch
from PIL import Image, ImageDraw
from torch.utils.data import DataLoader, TensorDataset

from workshop_ml.training import Patches, network, train

from .fixtures import render
from .reporting import append_record, commit_id, cpu_hardware, previous, read, write

CLASSES = ("empty", "cell", "marker")
SIZE = 64
EPOCHS = 5
TRAIN_SEED, TEST_SEED, MODEL_SEED = 274, 7331, 41
CLASSIFIER_LR = 0.0003
CLASSIFIER_BATCH = 6
# Maximum tolerated absolute change from each comparable reference.
TOLERANCES = {
    "dice": 0.04,
    "iou": 0.05,
    "empty_false_positive_rate": 0.0,
    "accuracy": 0.04,
    "balanced_accuracy": 0.04,
    "macro_f1": 0.04,
}


def phantom_split(root, seed, per_class):
    """Use separate draws for the annotated geometry and the background noise."""
    root.mkdir()
    rng = np.random.default_rng(seed)
    digest = hashlib.sha256()
    cases, labels = [], []
    for index in range(per_class * len(CLASSES)):
        label = index % len(CLASSES)
        width, height = (int(n) for n in rng.integers(20, 40, size=2))
        x = int(rng.integers(0, SIZE - width + 1))
        y = int(rng.integers(0, SIZE - height + 1))
        objects = [[label - 1, x, y, x + width, y + height]] if label else []
        image = render(SIZE, SIZE, objects, int(rng.integers(2**32)))
        mask = Image.new("L", image.size)
        if label:
            draw = ImageDraw.Draw(mask)
            shape = draw.ellipse if label == 1 else draw.rectangle
            shape((x, y, x + width - 1, y + height - 1), fill=255)
        digest.update(bytes([label]) + image.tobytes() + mask.tobytes())
        paths = {"image": root / f"{index}.png", "mask": root / f"{index}-mask.png"}
        image.save(paths["image"])
        mask.save(paths["mask"])
        cases.append(paths)
        labels.append(label)
    patches = Patches(cases, size=SIZE)
    images, masks = zip(*patches, strict=True)
    return torch.stack(images), torch.stack(masks), torch.tensor(labels), digest.hexdigest()


def segmentation_scores(prediction, reference):
    if reference.shape != prediction.shape or reference.ndim != 4 or reference.shape[1] != 1:
        raise ValueError("Expected aligned N x 1 x H x W binary masks")
    pred, truth = prediction.bool().flatten(1), reference.bool().flatten(1)
    positive = truth.any(dim=1)
    if not positive.any() or positive.all():
        raise ValueError("Include both foreground and empty reference images")
    hits = (pred & truth).sum(1)[positive]
    dice = 2 * hits / (pred.sum(1) + truth.sum(1))[positive]
    iou = hits / (pred | truth).sum(1)[positive]
    return {
        "dice": dice.mean().item(),
        "iou": iou.mean().item(),
        "empty_false_positive_rate": pred[~positive].any(dim=1).float().mean().item(),
    }


def classification_scores(prediction, truth):
    n = len(CLASSES)
    if prediction.shape != truth.shape or truth.ndim != 1 or not truth.numel():
        raise ValueError("Expected one prediction and one reference class per image")
    if min(truth.min(), prediction.min()) < 0 or max(truth.max(), prediction.max()) >= n:
        raise ValueError("Unknown phantom class")
    matrix = torch.bincount(n * truth + prediction, minlength=n * n).reshape(n, n)
    support = matrix.sum(1)
    if not support.all():
        raise ValueError("All reference classes must be represented")
    correct = matrix.diag()
    return {
        "accuracy": (correct.sum() / support.sum()).item(),
        "balanced_accuracy": (correct / support).mean().item(),
        "macro_f1": (2 * correct / (support + matrix.sum(0))).mean().item(),
        "confusion_matrix": matrix.tolist(),
    }


def fit_classifier(images, labels):
    model = timm.create_model(
        "resnet18", pretrained=False, num_classes=len(CLASSES), norm_layer="groupnorm"
    )
    batches = DataLoader(TensorDataset(images, labels), batch_size=CLASSIFIER_BATCH, shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=CLASSIFIER_LR)
    for _ in range(EPOCHS):
        for batch, target in batches:
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(model(batch), target)
            if not torch.isfinite(loss):
                raise ValueError("Non-finite classification loss")
            loss.backward()
            optimizer.step()
    return model


@torch.inference_mode()
def measure(model, images, repeats):
    model.eval()
    warm = model(images)
    if not torch.isfinite(warm).all():
        raise ValueError("Non-finite model output")
    timings = []
    for _ in range(repeats):
        start = time.perf_counter()
        output = model(images)
        timings.append((time.perf_counter() - start) * 1000)
        if not torch.equal(output, warm):
            raise RuntimeError("Predictions changed between CPU inference passes")
    return warm, {
        "median": statistics.median(timings),
        "p95": sorted(timings)[math.ceil(0.95 * repeats) - 1],
        "samples": timings,
    }


def evaluate(repeats):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with TemporaryDirectory() as tmp:
        train_x, train_y, train_labels, train_hash = phantom_split(
            Path(tmp) / "train", TRAIN_SEED, 8
        )
        test_x, test_y, test_labels, test_hash = phantom_split(Path(tmp) / "test", TEST_SEED, 6)
    torch.manual_seed(MODEL_SEED)
    segmenter = train(network(), TensorDataset(train_x, train_y), EPOCHS, lambda *_: None)
    masks, seg_time = measure(segmenter, test_x, repeats)
    torch.manual_seed(MODEL_SEED)
    classifier = fit_classifier(train_x, train_labels)
    logits, class_time = measure(classifier, test_x, repeats)
    return {
        "commit": commit_id(),
        "date": datetime.now(timezone.utc).isoformat(),
        "protocol": {
            "revision": 1,
            "training_sha256": train_hash,
            "evaluation_sha256": test_hash,
            "train_cases": len(train_x),
            "test_cases": len(test_x),
            "classes": list(CLASSES),
            "image_size": SIZE,
            "model_seed": MODEL_SEED,
            "epochs": EPOCHS,
            "device": "cpu",
            "threads": 1,
            "segmenter": "unet/tu-resnet18",
            "mask_logit_threshold": 0.0,
            "train_seed": TRAIN_SEED,
            "test_seed": TEST_SEED,
            "classifier": "resnet18",
            "classifier_norm": "groupnorm",
            "classifier_batch": CLASSIFIER_BATCH,
            "classifier_adamw_lr": CLASSIFIER_LR,
        },
        "hardware": cpu_hardware(1),
        "versions": {
            p: version(p)
            for p in ("torch", "timm", "segmentation-models-pytorch", "albumentations")
        },
        "quality": {
            **segmentation_scores(masks > 0, test_y),
            **classification_scores(logits.argmax(1), test_labels),
        },
        "inference_ms": {"segmentation": seg_time, "classification": class_time},
    }


def regressions(current, reference):
    if current["protocol"] != reference["protocol"]:
        raise ValueError(
            "Reference protocol mismatch: review the changed dataset or training recipe"
        )
    failed = []
    for metric, tolerance in TOLERANCES.items():
        drop = reference["quality"][metric] - current["quality"][metric]
        if metric == "empty_false_positive_rate":
            drop = -drop
        if drop > tolerance + 1e-8:
            failed.append(metric)
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", type=Path, default=Path("reports/segmentation-classification"))
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Use a positive number of inference repeats")
    record = evaluate(args.repeats)
    history = read(args.history) if args.history else []
    last = previous(history, record)
    checks = {}
    if args.baseline:
        checks["reference"] = regressions(record, read(args.baseline))
    if last:
        checks["previous"] = regressions(record, last)
    write(args.output / "run.json", record)
    write(args.output / "comparison.json", checks)
    write(args.output / "history.json", append_record(history, record))
    lines = ["### Segmentation and classification", "", "| Metric | Value |", "| --- | ---: |"]
    for key in TOLERANCES:
        lines.append(f"| {key} | {record['quality'][key]:.4f} |")
    for task, timing in record["inference_ms"].items():
        lines.append(f"| {task} median inference (ms) | {timing['median']:.1f} |")
    for source, failed in checks.items():
        lines.append(f"| {source} | {', '.join(failed) if failed else 'passed'} |")
    summary = "\n".join(lines) + "\n"
    (args.output / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    if target := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(summary)
    return int(any(checks.values()))


if __name__ == "__main__":
    raise SystemExit(main())
