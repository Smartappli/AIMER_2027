"""Audit tiled detections, annotation coordinates, paired masks and patch labels."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from benchmarks.practical_audit_sources import DATA, read_csv
from workshop_ml import images, paired_masks
from workshop_ml.input_profile import valid_boxes
from workshop_ml.profile_summary import assess_with_coverage
from workshop_ml.tile_instances import Instance, deduplicate, overlap


def stitch():
    """Simulated proposals in image coordinates from two overlapping tiles."""
    with images.open_image(DATA / "coins.png") as image:
        tiles = [(x, y) for _, x, y, _, _ in images.windows(image, tile=128, overlap=76)]
    proposals = [
        Instance(0, 0.96, (12, 22, 53, 62), tiles[0], None),
        Instance(0, 0.95, (64, 15, 111, 62), tiles[0], None),
        Instance(0, 0.80, (73, 15, 120, 62), tiles[1], None),
        Instance(0, 0.90, (124, 15, 172, 62), tiles[1], None),
    ]
    runs = {}
    for threshold in (0.4, 0.6, 0.8):
        kept = deduplicate(proposals, threshold, 128)
        runs[str(threshold)] = {"kept": [i for i, item in enumerate(proposals) if item in kept]}
    return {
        "boxes": [list(p.box) for p in proposals],
        "iou": round(overlap(proposals[1], proposals[2]), 5),
        "runs": runs,
    }


def crop():
    """Distinguish a valid box from a faithful coordinate transformation."""
    left, top, width, height = 80, 60, 160, 250
    original = [110, 81, 197, 302]
    runs = {}
    with Image.open(DATA / "eagle.png") as image, TemporaryDirectory() as tmp:
        path = Path(tmp) / "crop.png"
        image.crop((left, top, left + width, top + height)).save(path)
        with images.open_image(path) as patch:
            for x in (0, 60, 80):
                for y in (0, 60):
                    box = [value - delta for value, delta in zip(original, [x, y] * 2, strict=True)]
                    valid = valid_boxes([[[0, *box]]], patch)
                    runs[f"{x}/{y}"] = {
                        "box": box,
                        "valid": valid,
                        "error": abs(left - x) + abs(top - y),
                    }
    return {"original": original, "crop": [left, top, width, height], "runs": runs}


def paired():
    """Evaluate every variant on the same six masks, one teaching unit per digit."""

    def digits(suffix):
        with Image.open(DATA / f"digits{suffix}.png") as strip:
            return np.hsplit(np.array(strip), 6)

    masks = digits("")
    baseline = digits("-base")
    runs = {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        cases = []
        for i, mask in enumerate(masks):
            case = {"patient": str(i)}
            for role in ("image", "mask", "baseline", "candidate"):
                case[role] = f"{i}-{role}.png"
            cases.append(case)
            Image.fromarray(mask).save(root / case["image"])
            Image.fromarray(mask).save(root / case["mask"])
            Image.fromarray(baseline[i]).save(root / case["baseline"])
        manifest = root / "pairs.json"
        manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        for key in ("A", "B", "C"):
            for case, prediction in zip(cases, digits("-" + key.lower()), strict=True):
                Image.fromarray(prediction).save(root / case["candidate"])
            report = paired_masks.compare(manifest)
            dice = report["dice_on_positive_cases"]
            transitions = report["positive_case_transitions"]["counts"]
            runs[key] = {
                "baseline": round(dice["baseline"], 4),
                "candidate": round(dice["candidate"], 4),
                "lost": transitions["overlap"]["empty"] + transitions["overlap"]["disjoint"],
            }
    return {"runs": runs}


def target():
    """A Landsat row has one centre class, not a dense segmentation mask."""
    patches = read_csv(DATA / "landsat.csv")
    report = {
        "images": len(patches),
        "formats": {"2d": len(patches)},
        "misaligned_masks": 0,
        "annotations": {"image_labels": len(patches), "masks": 0, "instances": 0},
    }
    runs = {}
    for goal in ("count", "classification", "segmentation"):
        descriptors, coverage = assess_with_coverage(report, goal)
        runs[goal] = {
            "ready": descriptors["data_status"] == "ready",
            "annotated": coverage["annotated"],
        }
    first = patches[0]
    return {
        "bands": [[int(first[f"Attribute{i}"]) for i in range(b, 37, 4)] for b in range(1, 5)],
        "classes": [int(r["class"]) for r in patches],
        "runs": runs,
    }
