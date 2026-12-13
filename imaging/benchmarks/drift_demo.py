"""Run a synthetic site/device comparison without reading a study directory."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from workshop_ml import image_drift

SCENARIOS = (
    "swap",
    "contrast",
    "false-alarm",
    "replacement",
    "missing",
    "weights",
    "disjoint",
    "stable",
)


def _rows(scenario, current):
    # Device, patient within this period, intensity, contrast, truth and prediction.
    # Bit patterns identify the two halves of a binary mask. Zero is an empty mask.
    if scenario == "swap":
        for device, bright in (("A", current), ("B", not current)):
            mean = 70 if bright else 30
            yield device, device, mean, 10, 1, 0 if bright else 1
            yield device, device, mean, 10, 0, 0
    elif scenario == "contrast":
        yield "A", 1, 60, 10 if current else 50, 1, 1
    elif scenario == "false-alarm":
        yield "A", 1, 60, 20, 0, int(current)
        yield "A", 2, 60, 20, 1, 1
    elif scenario == "replacement":
        yield "new" if current else "old", 1, 60, 20, 1, 1
    elif scenario == "missing":
        yield "A", 1, 60, 20, 1, 1
        if not current:
            yield "A", 2, 60, 20, 0, 0
    elif scenario == "weights":
        yield "A", 1, 10, 5, 1, 1
        yield "B", 1, 30, 5, 1, 1
        yield "A", 2, 80, 5, 1, 0
    elif scenario == "disjoint":
        yield "A", 1, 60, 20, 1, 2 if current else 3
    elif scenario == "stable":
        yield "A", 1, 60, 20, 1, 1
        yield "A", 2, 60, 20, 0, 0


def _manifest(root, scenario, current):
    root.mkdir()
    cases = []
    for index, (device, patient, mean, contrast, truth, prediction) in enumerate(
        _rows(scenario, current)
    ):
        # Change the position of two equal halves while keeping their intensities exact.
        # Each input PNG has distinct pixels even if its statistics are unchanged.
        half = np.roll(np.arange(32) < 16, 2 * index + int(current))
        image = np.where(half, mean + contrast, mean - contrast)
        case = {"site": "S", "device": device, "patient": f"demo-{int(current)}-{patient}"}
        for field, pixels in (
            ("image", image),
            ("mask", np.where(half, truth & 1, truth >> 1)),
            ("prediction", np.where(half, prediction & 1, prediction >> 1)),
        ):
            case[field] = f"{index}-{field}.png"
            Image.fromarray(np.tile(pixels, (16, 1)).astype(np.uint8)).save(root / case[field])
        cases.append(case)
    # These hashes identify the exercise. No model is trained or loaded.
    record = {
        "cases": cases,
        "checkpoint_sha256": hashlib.sha256(b"demo-only-no-trained-model").hexdigest(),
        "protocol_sha256": hashlib.sha256(b"synthetic-halves-v1").hexdigest(),
    }
    manifest = root / "manifest.json"
    manifest.write_text(json.dumps(record), encoding="utf-8")
    return manifest


def _number(value):
    return "null" if value is None else f"{value:.4g}"


def _preview(report):
    rows = [["site/device", "intensity", "contrast", "Dice", "no_overlap", "false_alarm"]]
    for group in report["groups"]:
        columns = [f"{group['site']}/{group['device'] or '*'}"]
        if group["status"] != "compared":
            rows.append([*columns, group["status"], "-", "-", "-", "-"])
            continue
        for metric in ("intensity", "contrast"):
            values = group["channels"]["gray"][metric]
            columns.append(
                f"{_number(values['reference_mean'])}->{_number(values['current_mean'])}"
            )
        for metric in (
            "dice_on_positive_cases",
            "no_overlap_fraction_on_positive_cases",
            "false_positive_fraction_on_negative_cases",
        ):
            values = group["performance"][metric]
            columns.append(
                f"{_number(values['reference']['mean'])}->{_number(values['current']['mean'])}"
            )
        rows.append(columns)
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    for row in rows:
        print(
            "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument(
        "--json",
        action="store_true",
        help="Run the full local report, optionally with image_drift limits",
    )
    args, limits = parser.parse_known_args(argv)
    if limits and not args.json:
        parser.error("Use --json to apply the image_drift review limits.")
    with tempfile.TemporaryDirectory() as tmp:
        reference = _manifest(Path(tmp) / "reference", args.scenario, False)
        current = _manifest(Path(tmp) / "current", args.scenario, True)
        if args.json:
            image_drift.main(
                [str(reference), str(current), "--by-site-device", "--with-segmentation", *limits]
            )
        else:
            _preview(image_drift.compare_by_site(reference, current, segmentation=True))


if __name__ == "__main__":
    main()
