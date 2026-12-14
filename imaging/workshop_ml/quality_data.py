"""Content-addressed inventory of the image/annotation pairs actually used for training."""

import hashlib
import json
from pathlib import Path

import numpy as np


class ReviewFailure(ValueError):
    """Fixed reason codes are safe to publish in the study audit."""


def check_class_shift(counts, previous, threshold, *, reviewed=False):
    if (
        not previous
        or not counts
        or len(counts) != len(previous)
        or not all(type(n) is int and n >= 0 for n in counts + previous)
        or not sum(counts)
        or not sum(previous)
    ):
        raise ReviewFailure("invalid_inventory")
    shift = max(
        abs(a / sum(counts) - b / sum(previous)) for a, b in zip(counts, previous, strict=True)
    )
    if shift > threshold and not reviewed:
        raise ReviewFailure("class_drift")
    return shift


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(pairs, classes, samples):
    entries = []
    counts = [0] * classes
    for image, annotation, histogram in pairs:
        entries.append((file_hash(image), file_hash(annotation) if annotation else "empty"))
        for index, value in enumerate(histogram):
            counts[index] += int(value)
    encoded = json.dumps(sorted(entries), separators=(",", ":")).encode()
    return {
        "fingerprint": hashlib.sha256(encoded).hexdigest(),
        "class_counts": counts,
        "samples": samples,
    }


def segmentation_inventory(data):
    from .images import binary_mask, open_image, windows

    pairs = []
    seen = set()
    for case, _ in data.items:
        pair = (case["image"], case["mask"])
        if pair not in seen:
            seen.add(pair)
            with open_image(pair[1], mask=True) as src:
                positive = 0
                total = 0
                for win in windows(src, 512):
                    mask = binary_mask(src.region(*win))
                    total += mask.size
                    positive += np.count_nonzero(mask)
            pairs.append((*pair, (total - positive, positive)))
    return inventory(pairs, 2, len(data))


def detector_inventory(data, class_count):
    from ultralytics.data.utils import img2label_paths

    pairs = []
    for parsed in data.labels:
        image = parsed["im_file"]
        label = img2label_paths([image])[0]
        indices = parsed["cls"].ravel().astype(int)
        counts = np.bincount(indices, minlength=class_count)
        pairs.append((image, label if Path(label).is_file() else None, counts))
    return inventory(pairs, class_count, len(data))


def metadata(snapshot):
    return {
        "data_fingerprint": snapshot["fingerprint"],
        "class_counts": json.dumps(snapshot["class_counts"]),
    }
