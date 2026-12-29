"""Paired synthetic fields and threshold-independent image-level scoring."""

import hashlib

import numpy as np

from .fixtures import render

LABELS = ("cell", "marker")
STATES = ((0, 0), (1, 0), (0, 1), (1, 1))
SIZE = 64
THRESHOLD = 0.5
BINS = 10


def _box(rng, label):
    width, height = map(int, rng.integers(16, 33, size=2))
    x = int(rng.integers(SIZE - width + 1))
    y = int(rng.integers(SIZE - height + 1))
    return label, x, y, x + width, y + height


def _objects(rng, state):
    if state != (1, 1):
        return [_box(rng, label) for label, present in enumerate(state) if present]
    # The marker is drawn last. Keep at least 75% of the cell's bounding box clear.
    for _ in range(256):
        cell, marker = _box(rng, 0), _box(rng, 1)
        _, x, y, r, b = cell
        _, u, v, s, t = marker
        overlap = max(0, min(r, s) - max(x, u)) * max(0, min(b, t) - max(y, v))
        if 4 * overlap <= (r - x) * (b - y):
            return [cell, marker]
    raise RuntimeError("Could not place both objects visibly")


def fields(seed, per_state):
    if per_state < 1:
        raise ValueError("Require at least one field per state")
    geometry, noise = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(2))
    truth = np.tile(np.array(STATES, dtype=np.uint8), (per_state, 1))
    images = np.empty((len(truth), SIZE, SIZE, 3), dtype=np.uint8)
    for i, state in enumerate(truth):
        objects = _objects(geometry, tuple(state))
        images[i] = np.asarray(render(SIZE, SIZE, objects, int(noise.integers(2**32))))
    return images, truth


def dataset(train_count, test_count):
    seen = set()
    splits, fingerprints = {}, {}
    for name, seed, count in (("train", 274, train_count), ("test", 7331, test_count)):
        images, truth = fields(seed, count)
        digest = hashlib.sha256()
        for image, target in zip(images, truth, strict=True):
            key = hashlib.sha256(image.tobytes()).digest()
            if key in seen:
                raise ValueError("Repeated image within or across splits")
            seen.add(key)
            digest.update(key + target.tobytes())
        splits[name] = images, truth
        fingerprints[name] = {"seed": seed, "cases": len(truth), "sha256": digest.hexdigest()}
    return splits, fingerprints


def _binary(y, p):
    positives, negatives = int(y.sum()), int((~y).sum())
    if not positives or not negatives:
        raise ValueError("Both positive and negative examples required per label")
    pred = p >= THRESHOLD
    tp, fp = int((pred & y).sum()), int((pred & ~y).sum())
    fn, tn = positives - tp, negatives - fp
    # Group equal scores before computing precision, so tie order cannot affect AP.
    order = np.argsort(-p, kind="stable")
    ends = np.flatnonzero(np.r_[np.diff(p[order]) != 0, True])
    hits = y[order].cumsum()[ends]
    ap = np.sum(np.diff(np.r_[0, hits]) * hits / (ends + 1)) / positives
    bins = np.minimum((p * BINS).astype(int), BINS - 1)
    reliability = []
    ece = 0.0
    for i in range(BINS):
        mask = bins == i
        n = int(mask.sum())
        if n:
            prob, observed = float(p[mask].mean()), float(y[mask].mean())
            ece += n * abs(prob - observed) / len(p)
            reliability.append(dict(bin=i, count=n, probability=prob, observed=observed))
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        ap=float(ap),
        f1=2 * tp / (2 * tp + fp + fn),
        sensitivity=tp / positives,
        specificity=tn / negatives,
        brier=float(np.square(p - y).mean()),
        ece=ece,
        reliability=reliability,
    )


def scores(truth, probabilities):
    y = np.asarray(truth)
    p = np.asarray(probabilities, dtype=np.float64)
    if y.ndim != 2 or y.shape[1] != len(LABELS) or not len(y) or y.shape != p.shape:
        raise ValueError("Expected aligned non-empty N x 2 arrays")
    if not np.isin(y, [0, 1]).all() or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("Expected binary targets and finite probabilities in [0, 1]")
    y = y.astype(bool)
    per_label = {label: _binary(y[:, i], p[:, i]) for i, label in enumerate(LABELS)}
    macro = {
        key: float(np.mean([row[key] for row in per_label.values()]))
        for key in ("ap", "f1", "sensitivity", "specificity", "brier", "ece")
    }
    pred = p >= THRESHOLD
    empty, mixed = ~y.any(1), y.all(1)
    return {
        "mAP": macro.pop("ap"),
        **{"macro_" + key: value for key, value in macro.items()},
        "micro": _binary(y.ravel(), p.ravel()),
        "exact_match": float((pred == y).all(1).mean()),
        "empty_fpr": float(pred[empty].any(1).mean()) if empty.any() else None,
        "both_recall": float(pred[mixed].all(1).mean()) if mixed.any() else None,
        "per_label": per_label,
    }
