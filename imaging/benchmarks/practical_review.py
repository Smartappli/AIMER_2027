"""Reproduce the two offline labs on localization and agreement.

The CC0 samples, credits and original file hashes are in docs/practical-data/review.
The cup annotation and both rules for reading the silhouette are teaching examples.
"""

from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from workshop_ml.count_metrics import iou, metrics
from workshop_ml.reader_agreement import presence_scores

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data"


def _shift_cup(reference, offset):
    left, top, right, bottom = reference
    box = [left + offset, top, right + offset, bottom]
    detection = {"class_id": 0, "confidence": 1.0, "bbox_xyxy": box}
    plane = {"count": 1, "instances": [detection]}
    report = {"cases": [{"planes": [plane]}]}
    labels = [[0, *reference]]
    scores = metrics(report, [[labels]], ["cup"], localization=True)
    return {
        "offset": offset,
        "box": box,
        # The matched-IoU mean is undefined when the box falls below 0.50.
        "iou": iou(box, reference),
        "match50": scores["tp"] == 1,
        "match75": scores["precision_iou75"] == 1,
        "count": plane["count"],
    }


def boxes():
    path = "review/coffee.png"
    with Image.open(DATA / path) as photo:
        width, height = photo.size
    reference = [172, 18, 412, 310]  # Cup including its handle, excluding the saucer.
    return {
        "image": path,
        "width": width,
        "height": height,
        "reference": reference,
        "runs": [_shift_cup(reference, offset) for offset in range(0, 101, 10)],
    }


def _compare(a, coverage, threshold):
    b = [fraction >= threshold / 100 for fraction in coverage]
    pairs = Counter(zip(a, b, strict=True))
    both, neither = pairs[True, True], pairs[False, False]
    a_only, b_only = pairs[True, False], pairs[False, True]
    scores = presence_scores(both, a_only, b_only, neither)
    return {
        "threshold": threshold,
        "b": b,
        "both": both,
        "aOnly": a_only,
        "bOnly": b_only,
        "neither": neither,
        "observed": scores["observed"],
        "positive": scores["positive"],
        "negative": scores["negative"],
        "kappa": scores["cohen_kappa"],
    }


def agreement():
    """Apply two scripted rules to tiles of one image, without a reference reading."""
    path = "review/horse.png"
    with Image.open(DATA / path) as image:
        width, height = image.size
        black = np.asarray(image.convert("L")) == 0
    # Average within each tile and enumerate tiles left to right, then top to bottom.
    tiles = black.reshape(4, height // 4, 4, width // 4)
    coverage = tiles.mean(axis=(1, 3)).ravel().tolist()
    a = [fraction >= 0.20 for fraction in coverage]
    return {
        "image": path,
        "width": width,
        "height": height,
        "columns": 4,
        "rows": 4,
        "coverage": coverage,
        "a": a,
        "runs": [_compare(a, coverage, threshold) for threshold in (10, 15, 20, 30, 60)],
    }


def build():
    return {"boxes": boxes(), "agreement": agreement()}
