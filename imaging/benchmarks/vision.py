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
from torch.nn import functional as F
from torch.utils.data import DataLoader, TensorDataset

from workshop_ml.explain import (
    class_occlusion,
    tensor_digest,
    tensor_fingerprint,
    write_explanation,
)
from workshop_ml.resources import ProcessResources
from workshop_ml.training import Patches, network, train

from .fixtures import render
from .reporting import append_record, commit_id, cpu_hardware, previous, read, write

CLASSES = ("empty", "cell", "marker")
SIZE = 64
EPOCHS = 5
TRAIN_SEED, TEST_SEED, MODEL_SEED = 274, 7331, 41
AUGMENTATION_SEED = 143
CLASSIFIER_LR = 0.0003
CLASSIFIER_BATCH = 6
CONTRAST_FACTOR = 0.60
CONTRAST_TOLERANCES = {"boundary_f1_px1": 0.05, "multiclass_brier": 0.05}
# Maximum tolerated absolute change from each comparable reference.
TOLERANCES = {
    "dice": 0.04,
    "iou": 0.05,
    "empty_false_positive_rate": 0.0,
    "accuracy": 0.04,
    "balanced_accuracy": 0.04,
    "macro_f1": 0.04,
}


def phantom_split(root, seed, per_class, *, augmentation_seed=None):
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
    patches = Patches(cases, size=SIZE, augmentation_seed=augmentation_seed)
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
    tp = int((pred & truth).sum())
    fp = int((pred & ~truth).sum())
    tn = int((~pred & ~truth).sum())
    fn = int((~pred & truth).sum())
    return {
        "dice": dice.mean().item(),
        "iou": iou.mean().item(),
        "empty_false_positive_rate": pred[~positive].any(dim=1).float().mean().item(),
        "pixel_precision": tp / (tp + fp) if tp + fp else 0.0,
        "pixel_sensitivity": tp / (tp + fn),
        "pixel_specificity": tn / (tn + fp),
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
    predicted = matrix.sum(0)
    negatives = support.sum() - support
    specificity = (negatives - (predicted - correct)) / negatives
    per_class = {
        label: {
            "support": int(support[index]),
            "precision": float(correct[index] / predicted[index].clamp(min=1)),
            "sensitivity": float(correct[index] / support[index]),
            "specificity": float(specificity[index]),
            "f1": float(2 * correct[index] / (support[index] + predicted[index])),
        }
        for index, label in enumerate(CLASSES)
    }
    return {
        "accuracy": (correct.sum() / support.sum()).item(),
        "balanced_accuracy": (correct / support).mean().item(),
        "macro_f1": (2 * correct / (support + predicted)).mean().item(),
        "confusion_matrix": matrix.tolist(),
        "per_class": per_class,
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


def boundary_f1(prediction, reference):
    """Micro boundary F1 within one pixel in the 8-connected neighbourhood."""

    def boundary(mask):
        x = mask.float()
        eroded = -F.max_pool2d(-F.pad(x, (1, 1, 1, 1)), 3, stride=1)
        return (x > eroded).float()

    p, t = boundary(prediction), boundary(reference)
    if not p.any() and not t.any():
        return 1.0
    precision = (p * F.max_pool2d(t, 3, stride=1, padding=1)).sum() / p.sum().clamp(min=1)
    recall = (t * F.max_pool2d(p, 3, stride=1, padding=1)).sum() / t.sum().clamp(min=1)
    return (2 * precision * recall / (precision + recall).clamp(min=1e-12)).item()


def model_state_sha256(model):
    """Bind the sorted parameter and persistent buffer names to their tensor digests."""
    digest = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        encoded = name.encode("utf-8")
        digest.update(len(encoded).to_bytes(4, "big"))
        digest.update(encoded)
        _, value_digest = tensor_digest(value)
        digest.update(value_digest)
    return digest.hexdigest()


def evaluate(
    repeats,
    *,
    augmentation=False,
    explain_case=None,
    explain_grid=4,
    explain_baseline="mean",
    output=None,
    low_contrast=False,
):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with TemporaryDirectory() as tmp:
        train_x, train_y, train_labels, train_hash = phantom_split(
            Path(tmp) / "train",
            TRAIN_SEED,
            8,
            augmentation_seed=AUGMENTATION_SEED if augmentation else None,
        )
        test_x, test_y, test_labels, test_hash = phantom_split(Path(tmp) / "test", TEST_SEED, 6)
    if low_contrast:
        test_x = 0.5 + CONTRAST_FACTOR * (test_x - 0.5)
    if explain_case is not None and not 0 <= explain_case < len(test_x):
        raise ValueError(f"Select an evaluation field between 0 and {len(test_x) - 1}")
    torch.manual_seed(MODEL_SEED)
    segmenter = train(network(), TensorDataset(train_x, train_y), EPOCHS, lambda *_: None)
    masks, seg_time = measure(segmenter, test_x, repeats)
    torch.manual_seed(MODEL_SEED)
    classifier = fit_classifier(train_x, train_labels)
    logits, class_time = measure(classifier, test_x, repeats)
    commit = commit_id()
    if explain_case is not None:
        field = test_x[explain_case]
        report = class_occlusion(
            classifier, field, CLASSES, grid=explain_grid, baseline=explain_baseline
        )
        report.update(
            field=explain_case,
            truth=CLASSES[test_labels[explain_case]],
            evaluation_sha256=test_hash,
            input_tensor=tensor_fingerprint(field),
            model_state_sha256=model_state_sha256(classifier),
            evaluation_contrast=(
                {"variant": "low-contrast", "factor": CONTRAST_FACTOR, "midpoint": 0.5}
                if low_contrast
                else {"variant": "original"}
            ),
            commit=commit,
            augmentation=augmentation,
        )
        directory = output / "class-explanation"
        write_explanation(directory, report)
        Image.fromarray((field * 255).round().byte().permute(1, 2, 0).numpy()).save(
            directory / "field.png"
        )
    protocol_variant = {}
    challenge_quality = {}
    if low_contrast:
        protocol_variant["evaluation_contrast"] = {
            "factor": CONTRAST_FACTOR,
            "midpoint": 0.5,
            "boundary_tolerance_px": 1,
            "transformed_sha256": hashlib.sha256(test_x.contiguous().numpy().tobytes()).hexdigest(),
        }
        probabilities = logits.softmax(dim=1)
        labels_one_hot = F.one_hot(test_labels, num_classes=len(CLASSES))
        challenge_quality = {
            "boundary_f1_px1": boundary_f1(masks > 0, test_y),
            "multiclass_brier": (probabilities - labels_one_hot).square().sum(1).mean().item(),
        }
    if augmentation:
        protocol_variant["augmentation"] = {
            "preset": "translation-brightness-contrast-v1",
            "seed": AUGMENTATION_SEED,
            "views_per_training_field": 1,
            "transformed_training_sha256": hashlib.sha256(
                (train_x * 255).round().byte().numpy().tobytes() + train_y.byte().numpy().tobytes()
            ).hexdigest(),
        }
    return {
        "commit": commit,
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
            **protocol_variant,
        },
        "hardware": cpu_hardware(1),
        "versions": {
            p: version(p)
            for p in ("torch", "timm", "segmentation-models-pytorch", "albumentations")
        },
        "quality": {
            **segmentation_scores(masks > 0, test_y),
            **classification_scores(logits.argmax(1), test_labels),
            **challenge_quality,
        },
        "inference_ms": {"segmentation": seg_time, "classification": class_time},
    }


def same_runtime(current, measurement):
    return current["hardware"] == measurement.get("hardware") and current[
        "versions"
    ] == measurement.get("versions")


def regressions(current, reference):
    if current["protocol"] != reference["protocol"]:
        raise ValueError(
            "Reference protocol mismatch: review the changed dataset or training recipe"
        )
    failed = []
    limits = TOLERANCES | (
        CONTRAST_TOLERANCES if "evaluation_contrast" in current["protocol"] else {}
    )
    reference_quality = next(
        (
            row["quality"]
            for row in reference.get("runtime_references", ())
            if same_runtime(current, row)
        ),
        reference["quality"],
    )
    for metric, tolerance in limits.items():
        drop = reference_quality[metric] - current["quality"][metric]
        if metric in {"empty_false_positive_rate", "multiclass_brier"}:
            drop = -drop
        if drop > tolerance + 1e-8:
            failed.append(metric)
    return failed


def augmentation_effect(treatment, control):
    protocol = dict(treatment["protocol"])
    if (
        not protocol.pop("augmentation", None)
        or protocol != control["protocol"]
        or treatment["commit"] != control["commit"]
    ):
        raise ValueError(
            "The control must use the same commit, source data and training recipe without augmentation"
        )
    return {
        metric: treatment["quality"][metric] - control["quality"][metric] for metric in TOLERANCES
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--low-contrast", action="store_true", help="Reduce contrast on held-out fields"
    )
    parser.add_argument(
        "--augmentation", action="store_true", help="Apply seeded transforms to training fields"
    )
    parser.add_argument("--control", type=Path, help="Unaugmented run.json for the same commit")
    parser.add_argument(
        "--explain-case",
        type=int,
        help="Export class occlusion for a synthetic evaluation field (0–17)",
    )
    parser.add_argument("--explain-grid", type=int, default=4, help="Occlusion cells per axis")
    parser.add_argument("--explain-baseline", choices=("mean", "zero"), default="mean")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("Use a positive number of inference repeats")
    if args.control and not args.augmentation:
        parser.error("--control requires --augmentation")
    if args.output is None:
        args.output = Path("reports/segmentation-classification")
        if args.augmentation:
            args.output = args.output / "augmentation"
        elif args.low_contrast:
            args.output = Path("reports/imaging-challenges/low-contrast")
    with ProcessResources() as usage:
        record = evaluate(
            args.repeats,
            augmentation=args.augmentation,
            explain_case=args.explain_case,
            explain_grid=args.explain_grid,
            explain_baseline=args.explain_baseline,
            output=args.output,
            low_contrast=args.low_contrast,
        )
        record["resources"] = usage.snapshot()
    for timing in record["inference_ms"].values():
        timing["fields_per_second"] = 1000 * record["protocol"]["test_cases"] / timing["median"]
    history = read(args.history) if args.history else []
    comparable_history = (
        [row for row in history if same_runtime(record, row)] if args.low_contrast else history
    )
    last = previous(comparable_history, record)
    checks = {}
    if args.baseline:
        checks["reference"] = regressions(record, read(args.baseline))
    if last:
        checks["previous"] = regressions(record, last)
    effect = augmentation_effect(record, read(args.control)) if args.control else None
    if effect is not None:
        record["change_from_unaugmented"] = effect
    write(args.output / "run.json", record)
    write(args.output / "comparison.json", checks)
    write(args.output / "history.json", append_record(history, record))
    title = (
        "### Training augmentation" if args.augmentation else "### Segmentation and classification"
    )
    lines = [title, "", "| Metric | Value |", "| --- | ---: |"]
    if args.low_contrast:
        lines[0] = "### Low-contrast classification and segmentation"
    for key in TOLERANCES | (CONTRAST_TOLERANCES if args.low_contrast else {}):
        lines.append(f"| {key} | {record['quality'][key]:.4f} |")
    for task, timing in record["inference_ms"].items():
        lines.append(f"| {task} median inference (ms) | {timing['median']:.1f} |")
        lines.append(f"| {task} fields per second | {timing['fields_per_second']:.2f} |")
    for key, value in record["resources"].items():
        lines.append(f"| {key} | {value} |")
    for source, failed in checks.items():
        lines.append(f"| {source} | {', '.join(failed) if failed else 'passed'} |")
    if effect is not None:
        lines += ["", "| Metric | Augmented minus control |", "| --- | ---: |"]
        lines.extend(f"| {key} | {value:+.4f} |" for key, value in effect.items())
    summary = "\n".join(lines) + "\n"
    (args.output / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    if target := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(summary)
    return int(any(checks.values()))


if __name__ == "__main__":
    raise SystemExit(main())
