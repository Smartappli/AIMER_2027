"""Explore label coverage on UCI regions and site weights on Palmer penguin counts.

See docs/practical-data/partitions/SOURCES.txt for licences and extraction details.
"""

import csv
import json
import tempfile
from collections import Counter
from itertools import product
from pathlib import Path

from PIL import Image

from workshop_ml import input_profile, profile_summary
from workshop_ml.aggregation_weights import capped_weights

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "partitions"


def _inspect(manifest, classes, restored, added):
    cases = []
    for index, label in enumerate(classes):
        if label == "grass" and not added:
            continue
        case = {"image": f"{index}.png"}
        if label != "window" or restored:
            case["label"] = label
        cases.append(case)
    manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")
    report = input_profile.inspect(manifest)
    descriptors, coverage = profile_summary.assess_with_coverage(report, "classification")
    # The profile checks annotation presence. Count represented classes separately.
    counts = Counter(case["label"] for case in cases if "label" in case)
    return {
        "restored": restored,
        "added": added,
        "images": report["images"],
        "annotated": coverage["annotated"],
        "status": descriptors["data_status"],
        "counts": [counts[label] for label in classes],
    }


def coverage():
    with (DATA / "regions.csv").open(encoding="ascii", newline="") as source:
        rows = list(csv.DictReader(source))
    classes = [row["class"].lower() for row in rows]
    rgb = [[round(float(row[channel])) for channel in ("red", "green", "blue")] for row in rows]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # UCI provides mean colours only. Use uniform swatches for the manifest.
        for index, colour in enumerate(rgb):
            Image.new("RGB", (3, 3), tuple(colour)).save(root / f"{index}.png")
        runs = [
            _inspect(root / "regions.json", classes, restored, added)
            for restored, added in product((False, True), repeat=2)
        ]
    return {"classes": classes, "rgb": rgb, "runs": runs}


def federated():
    with (DATA / "islands.csv").open(encoding="ascii", newline="") as source:
        sizes = {row["island"]: int(row["samples"]) for row in csv.DictReader(source)}
    runs = []
    for absent in (None, *sizes):
        active = {site: n for site, n in sizes.items() if site != absent}
        weights = dict(zip(active, capped_weights(list(active.values())), strict=True))
        # Keep a fixed display order and put a zero at the absent site's position.
        runs.append(
            {
                "absent": absent,
                "raw": [active.get(site, 0) for site in sizes],
                "capped": [weights.get(site, 0) for site in sizes],
            }
        )
    return {"sites": list(sizes), "sizes": list(sizes.values()), "runs": runs}


def build():
    return {"coverage": coverage(), "federated": federated()}
