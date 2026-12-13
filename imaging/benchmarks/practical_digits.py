"""Audit simulated train/test overlaps using two real handwritten threes.

Alpaydin, E. & Kaynak, C. (1998). Optical Recognition of Handwritten Digits.
UCI Machine Learning Repository, https://doi.org/10.24432/C50P49 (CC BY 4.0).
digits.csv contains unmodified rows 15 of optdigits.tra and 4 of optdigits.tes
(one-based). Only the fresh comparison uses the original test sample.
Source archive SHA-256: 0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0
"""

import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from workshop_ml import input_profile

SOURCE = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "digits.csv"


def _manifest(image):
    manifest = image.with_suffix(".json")
    manifest.write_text(json.dumps({"cases": [{"image": image.name}]}), encoding="utf-8")
    return manifest


def _compare(train_manifest, candidate):
    report = candidate.with_suffix(".pixels.json")
    profile = input_profile.inspect(
        train_manifest,
        test_manifest=_manifest(candidate),
        compare_files=True,
        pixel_report=report,
        compare_orientations=True,
    )
    local = json.loads(report.read_bytes())
    return {
        "kind": candidate.stem,
        "files": profile["file_overlaps"]["train_test"],
        "pixels": local["pixel_overlaps"]["train_test"],
        "orientations": local["orientation_overlaps"]["train_test"],
    }


def build():
    rows = np.loadtxt(SOURCE, dtype=int, delimiter=",")
    if rows.shape != (2, 65) or not np.all(rows[:, -1] == 3):
        raise ValueError("Expected two 8 × 8 digits labelled 3")
    pixels = rows[:, :-1]
    if pixels.min() < 0 or pixels.max() > 16:
        raise ValueError("Each block must contain 0 to 16 inked pixels")
    train, test = pixels.astype(np.uint8).reshape(2, 8, 8)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "train.png"
        image = Image.fromarray(train)
        image.save(source)
        shutil.copyfile(source, root / "copy.png")
        image.save(root / "recode.bmp")
        ImageOps.mirror(image).save(root / "mirror.png")
        Image.fromarray(test).save(root / "fresh.png")
        manifest = _manifest(source)
        runs = [
            _compare(manifest, root / filename)
            for filename in ("copy.png", "recode.bmp", "mirror.png", "fresh.png")
        ]
    return {
        "train": pixels[0].tolist(),
        "test": pixels[1].tolist(),
        "label": int(rows[0, -1]),
        "runs": runs,
    }
