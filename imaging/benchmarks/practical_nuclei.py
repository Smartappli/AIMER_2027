"""Score simulated detections on one manually annotated BBBC039v1 training field.

Caicedo et al. (2018), Broad Bioimage Benchmark Collection, Ljosa et al. (2012).
https://bbbc.broadinstitute.org/BBBC039 (CC0), plate 20589, file stem
IXMtest_P23_s7_w13B627CB9-6C57-4049-AAD7-6468A051DD24.

Use the matching files from https://data.broadinstitute.org/bbbc/BBBC039/ offline.
Copy masks/<stem>.png from masks.zip unchanged to docs/practical-data/labels.png
(SHA-256 2b16337f4dd83d1a8801df0e876dc8f45ad156d6691e70a0963ea422ea4bb14c).
Call prepare_preview with images/<stem>.tif from images.zip to recreate nuclei.png.
"""

import hashlib
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from workshop_ml.count_metrics import metrics

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data"
ARTIFACT_SCORE = 0.65
TIFF_SHA256 = "74b21a3855f7039a6599a740370fab0c4367f3eaf1ba7f85ba219234ac477459"


def prepare_preview(source):
    """Map the 16-bit field linearly from [120, 1836] to [0, 255], clipping and rounding.

    The window spans the minimum to the 99.9th percentile. Retain all 696 × 520 pixels.
    """
    raw = Path(source).read_bytes()
    if hashlib.sha256(raw).hexdigest() != TIFF_SHA256:
        raise ValueError("Expected the original BBBC039v1 P23_s7 TIFF.")
    with Image.open(BytesIO(raw)) as image:
        pixels = np.asarray(image, dtype=np.float64)
    scaled = (np.clip(pixels, 120, 1836) - 120) * 255 / (1836 - 120)
    Image.fromarray(np.rint(scaled).astype(np.uint8)).save(DATA / "nuclei.png")


def _boxes():
    # Adjacent nuclei have different colors. Separate disconnected uses of each color.
    with Image.open(DATA / "labels.png") as image:
        rgb = image.convert("RGB")
    pixels = np.asarray(rgb)
    boxes = []
    for _, color in rgb.getcolors():
        if color == (0, 0, 0):
            continue
        regions, _ = ndimage.label(np.all(pixels == color, axis=2))
        for y, x in ndimage.find_objects(regions):
            boxes.append([x.start, y.start, x.stop, y.stop])
    return sorted(boxes, key=lambda box: (box[1], box[0]))


def _run(boxes, scores, artifact, threshold, remove):
    candidates = list(zip(boxes, scores, strict=True))
    if not remove:
        candidates.append((artifact, ARTIFACT_SCORE))
    instances = [
        {"class_id": 0, "confidence": score, "bbox_xyxy": box}
        for box, score in candidates
        if score >= threshold
    ]
    plane = {"count": len(instances), "instances": instances}
    labels = [[0, *box] for box in boxes]
    result = metrics({"cases": [{"planes": [plane]}]}, [[labels]], ["nucleus"])
    return {
        "threshold": threshold,
        "remove": remove,
        "count": plane["count"],
        "tp": result["tp"],
        "fp": result["fp"],
        "fn": result["fn"],
    }


def build():
    """Simulate a weak last detection and a false positive over empty background."""
    boxes = _boxes()
    scores = [0.95] * (len(boxes) - 1) + [0.45]
    artifact = [500, 290, 530, 318]
    runs = [
        _run(boxes, scores, artifact, threshold, remove)
        for threshold in (0.4, 0.6, 0.8)
        for remove in (False, True)
    ]
    return {
        "boxes": boxes,
        "scores": scores,
        "artifact": artifact,
        "artifactScore": ARTIFACT_SCORE,
        "runs": runs,
    }
