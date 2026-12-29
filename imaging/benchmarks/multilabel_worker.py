"""One model and one seed per fresh CPU process. Called by vision_multilabel."""

import hashlib
import json
import math
import random
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import psutil
import timm
import torch
import torchvision
from ultralytics.nn.tasks import ClassificationModel

from .multilabel import LABELS, dataset, scores
from .reporting import write


def build(name):
    if name == "resnet18":
        return timm.create_model(
            "resnet18", pretrained=False, num_classes=2, norm_layer="groupnorm"
        )
    if name != "yolo26n-cls":
        raise ValueError(f"Unknown classifier {name}")
    model = ClassificationModel("yolo26n-cls.yaml", nc=2, verbose=False)
    head = model.model[-1]
    if not hasattr(head, "multi_label") or model.yaml.get("scale") != "n":
        raise RuntimeError("Expected Ultralytics YOLO26n with multi-label support")
    head.multi_label = True
    model.names = dict(enumerate(LABELS))
    return model


def tensors(split):
    images, targets = split
    x = torch.from_numpy(images).permute(0, 3, 1, 2).contiguous().float() / 255
    return x, torch.from_numpy(targets).float()


def fit(model, train, recipe, seed):
    x, y = tensors(train)
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe["lr"], weight_decay=0.01)
    criterion = torch.nn.BCEWithLogitsLoss()
    generator = torch.Generator().manual_seed(seed)
    losses = []
    order_hash = hashlib.sha256()
    for _ in range(recipe["epochs"]):
        order = torch.randperm(len(x), generator=generator)
        order_hash.update(order.numpy().tobytes())
        total = 0.0
        for indices in order.split(recipe["batch"]):
            optimizer.zero_grad(set_to_none=True)
            logits = model(x[indices])
            if not isinstance(logits, torch.Tensor) or logits.shape != y[indices].shape:
                raise RuntimeError("Expected N x 2 training logits")
            loss = criterion(logits, y[indices])
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            optimizer.step()
            total += loss.item() * len(indices)
        losses.append(total / len(x))
    return losses, order_hash.hexdigest()


@torch.inference_mode()
def measure(model, test, recipe):
    model.eval()
    x, _ = tensors(test)

    def predict(batch, check=False):
        result = model(batch)
        if isinstance(result, tuple):
            probs, logits = result
            if check and not torch.allclose(probs, logits.sigmoid(), atol=1e-7, rtol=1e-6):
                raise ValueError("Expected independent YOLO probabilities")
            return probs
        return result.sigmoid()

    # Each observation includes sigmoid, excludes tensor preparation and metrics.
    for _ in range(recipe["warmup"]):
        predict(x[:1], check=True)
    reference = torch.cat([predict(field, check=True) for field in x.split(1)])
    if reference.shape != (len(x), 2) or not torch.isfinite(reference).all():
        raise ValueError("Invalid inference output")
    timings = []
    for i in range(recipe["repeats"]):
        j = i % len(x)
        batch = x[j : j + 1]
        start = time.perf_counter_ns()
        output = predict(batch)
        timings.append((time.perf_counter_ns() - start) / 1e6)
        if not torch.equal(output, reference[j : j + 1]):
            raise RuntimeError("Non-repeatable inference")
    return reference.numpy(), {
        "median_ms": statistics.median(timings),
        "p95_ms": sorted(timings)[math.ceil(0.95 * len(timings)) - 1],
        "samples_ms": timings,
    }


def peak_mib():
    if sys.platform == "win32":
        return psutil.Process().memory_info().peak_wset / 2**20
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (2**20 if sys.platform == "darwin" else 1024)


def run(name, seed, recipe):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    # Exercise the compiled TorchVision extension, even for classification-only runs.
    torchvision.ops.nms(torch.zeros((1, 4)), torch.ones(1), 0.5)
    splits, fingerprints = dataset(recipe["train_per_state"], recipe["test_per_state"])
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    rss_before = psutil.Process().memory_info().rss / 2**20
    model = build(name)
    start = time.perf_counter()
    losses, order = fit(model, splits["train"], recipe, seed)
    train_seconds = time.perf_counter() - start
    probabilities, timing = measure(model, splits["test"], recipe)
    peak = peak_mib()
    return {
        "model": name,
        "seed": seed,
        "data": fingerprints,
        "order_sha256": order,
        "parameters": sum(t.numel() for t in model.parameters()),
        "state_mib": sum(t.numel() * t.element_size() for t in model.state_dict().values()) / 2**20,
        "rss_before_model_mib": rss_before,
        "peak_rss_mib": peak,
        "epoch_bce": losses,
        "train_seconds": train_seconds,
        "inference": timing,
        "probabilities": probabilities.tolist(),
        "quality": scores(splits["test"][1], probabilities),
    }


if __name__ == "__main__":
    config = json.load(sys.stdin)
    write(Path(sys.argv[1]), run(**config))
