"""Rebuild the browser exercise from the synthetic drift demo scenarios."""

import argparse
import json
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from benchmarks import drift_demo
from workshop_ml import image_drift

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "drift-data.js"
PERIODS = ("reference", "current")
SCORES = {
    "dice": "dice_on_positive_cases",
    "noOverlap": "no_overlap_fraction_on_positive_cases",
    "falseAlarm": "false_positive_fraction_on_negative_cases",
}


def _number(value):
    return int(value) if value is not None and value.is_integer() else value


def _pixels(path):
    with Image.open(path) as image:
        if image.mode != "L" or image.size != (32, 16):
            raise ValueError("The browser expects 32 × 16 grayscale images.")
        return np.asarray(image)


def _sample(root, case):
    # Check that the browser's two halves reproduce every pixel of all three PNGs.
    pixels = _pixels(root / case["image"])
    low, high = int(pixels.min()), int(pixels.max())
    start = int(np.argmax(pixels[0] > np.roll(pixels[0], 1)))
    bright = (np.arange(32) - start) % 32 < 16
    if low == high or not np.all(pixels == np.where(bright, high, low)):
        raise ValueError("Expected a repeated row with a bright half and a dark half.")
    sample = [low, high, start]
    for key in ("mask", "prediction"):
        mask = _pixels(root / case[key])
        first, second = int(mask[0, start]), int(mask[0, start - 1])
        if max(first, second) > 1 or not np.all(mask == np.where(bright, first, second)):
            raise ValueError("Expected a binary mask aligned with the two image halves.")
        sample.append(first | (second << 1))
    return sample


def _samples(manifest):
    samples = defaultdict(list)
    for case in json.loads(manifest.read_text(encoding="utf-8"))["cases"]:
        samples[case["device"]].append(_sample(manifest.parent, case))
    return samples


def _row(group, samples):
    row = {"device": group["device"], "status": group["status"]}
    for key in ("cases", "patients"):
        row[key] = [group[period][key] for period in PERIODS]
    if group["status"] == "compared":
        for key in ("intensity", "contrast"):
            metric = group["channels"]["gray"][key]
            row[key] = [_number(metric[f"{period}_mean"]) for period in PERIODS]
        for key, name in SCORES.items():
            metric = group["performance"][name]
            row[key] = [_number(metric[period]["mean"]) for period in PERIODS]
        if group["device"] is not None:
            row["samples"] = [period[group["device"]] for period in samples]
    return row


def _scenario(name):
    with tempfile.TemporaryDirectory() as tmp:
        reference = drift_demo._manifest(Path(tmp) / "reference", name, False)
        current = drift_demo._manifest(Path(tmp) / "current", name, True)
        report = image_drift.compare_by_site(reference, current, segmentation=True)
        samples = [_samples(reference), _samples(current)]
    return [_row(group, samples) for group in report["groups"]]


def render():
    lines = []
    for name in drift_demo.SCENARIOS:
        rows = json.dumps(_scenario(name), allow_nan=False, separators=(",", ":"))
        lines.append(f"  {json.dumps(name)}: {rows}")
    return "window.DRIFT_DATA = {\n" + ",\n".join(lines) + "\n};\n"


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
