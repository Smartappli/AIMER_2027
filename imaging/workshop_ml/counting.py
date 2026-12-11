"""Count independent instances in each image plane, with tile coordinates in level-0 pixels."""

import hashlib
import hmac
import json
import os
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from ultralytics import YOLO, __version__

from .images import open_image, rgb, windows

MAX_DETECTIONS = 3000


def counter(weights):
    path = Path(weights or "")
    if path.suffix.lower() != ".pt" or not path.is_file():
        raise ValueError("Configure a local hospital-trained .pt checkpoint in COUNT_WEIGHTS")
    pin = os.environ.get("COUNT_WEIGHTS_SHA256") or ""
    if not pin:
        registry = path.with_suffix(path.suffix + ".sha256")
        if not registry.is_file():
            raise ValueError("Enroll the trusted detector template SHA-256 before loading it")
        pin = registry.read_text(encoding="ascii").strip()
    # Load exactly the bytes whose digest was approved, even during a host-side replacement.
    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "detector.pt"
        digest = hashlib.sha256()
        with path.open("rb") as source, snapshot.open("wb") as target:
            while chunk := source.read(1024 * 1024):
                digest.update(chunk)
                target.write(chunk)
        if not hmac.compare_digest(digest.hexdigest(), pin):
            raise ValueError("Untrusted detector template")
        model = YOLO(str(snapshot))
    if model.task not in {"detect", "segment"}:
        raise ValueError("Counting requires detection or instance segmentation weights")
    model.count_checkpoint_sha256 = digest.hexdigest()
    return model


@dataclass
class Instance:
    label: int
    score: float
    box: tuple[int, int, int, int]
    tile: tuple[int, int]
    mask: np.ndarray | None


def predictions(model, src, window, size, confidence, iou, device=None):
    _, x, y, width, height = window
    bgr = np.ascontiguousarray(rgb(src.region(*window))[:, :, ::-1])
    output = model.predict(
        bgr,
        imgsz=size,
        conf=confidence,
        iou=iou,
        retina_masks=True,
        max_det=MAX_DETECTIONS,
        verbose=False,
        **({"device": device} if device is not None else {}),
    )[0]
    if output.boxes is None or not len(output.boxes):
        return
    boxes = output.boxes
    if len(boxes) >= MAX_DETECTIONS:
        raise ValueError("Detector output reached the per-tile limit; use smaller counting tiles")
    masks = output.masks
    if model.task == "segment" and (masks is None or len(masks.data) != len(boxes)):
        raise ValueError("Missing predicted instance masks")
    for idx, (coords, score, label) in enumerate(
        zip(
            boxes.xyxy.cpu().tolist(),
            boxes.conf.cpu().tolist(),
            boxes.cls.cpu().tolist(),
            strict=True,
        )
    ):
        left, top = np.maximum(0, np.floor(coords[:2])).astype(int).tolist()
        right, bottom = np.minimum([width, height], np.ceil(coords[2:])).astype(int).tolist()
        if left >= right or top >= bottom:
            continue
        mask = None
        if masks is not None:
            mask = masks.data[idx, top:bottom, left:right].cpu().numpy().astype(bool)
            if not mask.any():
                continue
        yield Instance(int(label), score, (x + left, y + top, x + right, y + bottom), (x, y), mask)


def overlap(a, b):
    ax, ay, ar, ab = a.box
    bx, by, br, bb = b.box
    x, y, r, bottom = max(ax, bx), max(ay, by), min(ar, br), min(ab, bb)
    if x >= r or y >= bottom:
        return 0
    if a.mask is None:
        intersection = (r - x) * (bottom - y)
        union = (ar - ax) * (ab - ay) + (br - bx) * (bb - by) - intersection
    else:
        intersection = np.count_nonzero(
            a.mask[y - ay : bottom - ay, x - ax : r - ax]
            & b.mask[y - by : bottom - by, x - bx : r - bx]
        )
        union = np.count_nonzero(a.mask) + np.count_nonzero(b.mask) - intersection
    return intersection / union


def deduplicate(instances, threshold, tile_size):
    """Match only between tiles and within one class. Preserve neighbors from the same tile."""
    grid = defaultdict(list)
    accepted = []
    observed_in = []
    for obj in sorted(instances, key=lambda detection: -detection.score):
        lft, top, right, bottom = obj.box
        cells = [
            (obj.label, x, y)
            for x in range(lft // tile_size, (right - 1) // tile_size + 1)
            for y in range(top // tile_size, (bottom - 1) // tile_size + 1)
        ]
        nearby = {idx for cell in cells for idx in grid[cell] if obj.tile not in observed_in[idx]}
        matches = [(overlap(obj, accepted[idx]), idx) for idx in nearby]
        best, idx = max(matches, default=(0, -1))
        if best >= threshold:
            observed_in[idx].add(obj.tile)
            continue
        for cell in cells:
            grid[cell].append(len(accepted))
        accepted.append(obj)
        observed_in.append({obj.tile})
    return accepted


def count(
    cases,
    model,
    output,
    progress,
    tile=640,
    overlap_px=128,
    confidence=0.25,
    iou=0.5,
    *,
    device=None,
):
    if not cases or not 0 < confidence <= 1 or not 0 < iou <= 1 or not 0 <= overlap_px < tile:
        raise ValueError("Invalid counting parameters")
    total = 0
    for case in cases:
        with open_image(case["image"]) as src:
            stride = tile - overlap_px
            total += (
                src.planes
                * (1 + (max(0, src.width - tile) + stride - 1) // stride)
                * (1 + (max(0, src.height - tile) + stride - 1) // stride)
            )
    progress(0, total)
    done = 0
    names = {int(label): str(name) for label, name in model.names.items()}
    results = []
    for case_id, case in enumerate(cases, 1):
        with open_image(case["image"]) as src:
            planes = []
            for z, fields in groupby(windows(src, tile, overlap_px), key=lambda field: field[0]):
                objects = []
                for field in fields:
                    objects.extend(predictions(model, src, field, tile, confidence, iou, device))
                    done += 1
                    progress(done, total)
                retained = deduplicate(objects, iou, tile)
                by_class = dict.fromkeys(names.values(), 0)
                audit = []
                for obj in retained:
                    name = names[obj.label]
                    by_class[name] += 1
                    audit.append(
                        {
                            "class_id": obj.label,
                            "class": name,
                            "confidence": round(obj.score, 5),
                            "bbox_xyxy": obj.box,
                        }
                    )
                planes.append(
                    {"plane": z, "by_class": by_class, "count": len(retained), "instances": audit}
                )
            result = {"case": case_id, "width": src.width, "height": src.height, "planes": planes}
            if "orthanc_instance_id" in case:
                result["orthanc_instance_id"] = case["orthanc_instance_id"]
            results.append(result)
    payload = {
        "unit": "instances-per-plane",
        "confidence": confidence,
        "iou": iou,
        "tile": tile,
        "overlap": overlap_px,
        "task": model.task,
        "ultralytics": __version__,
        "checkpoint_sha256": model.count_checkpoint_sha256,
        "max_detections_per_tile": MAX_DETECTIONS,
        "classes": names,
        "cases": results,
    }
    Path(output).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload
