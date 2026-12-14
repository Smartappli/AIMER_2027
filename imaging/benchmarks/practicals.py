"""Reproduce the scripted teaching examples used by the offline lab."""

import argparse
import json
from pathlib import Path

from benchmarks import (
    practical_analysis,
    practical_audit_images,
    practical_audit_tables,
    practical_decisions,
    practical_digits,
    practical_imaging,
    practical_masks,
    practical_nuclei,
    practical_partitions,
    practical_review,
    practical_views,
)

EXAMPLES = {
    "nuclei": practical_nuclei.build,
    "masks": practical_masks.build,
    "digits": practical_digits.build,
    "planes": practical_views.planes,
    "tiles": practical_views.tiles,
    "boxes": practical_review.boxes,
    "agreement": practical_review.agreement,
    "coverage": practical_partitions.coverage,
    "federated": practical_partitions.federated,
    "quorum": practical_decisions.quorum,
    "topic": practical_decisions.topic,
    "polarity": practical_imaging.polarity,
    "geometry": practical_imaging.geometry,
    "occlusion": practical_imaging.occlusion,
    "inventory": practical_imaging.inventory,
    "subjects": practical_analysis.subjects,
    "bootstrap": practical_analysis.bootstrap,
    "protocol": practical_analysis.protocol,
    "search": practical_analysis.search,
    "stitch": practical_audit_images.stitch,
    "crop": practical_audit_images.crop,
    "paired": practical_audit_images.paired,
    "target": practical_audit_images.target,
    "balance": practical_audit_tables.balance,
    "fixed": practical_audit_tables.fixed,
    "cell": practical_audit_tables.cell,
    "citation": practical_audit_tables.citation,
}
OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "examples.js"


def render():
    # A classic script keeps the page usable from file:// without a local server.
    rows = {name: build() for name, build in EXAMPLES.items()}
    return "window.EXAMPLES = " + json.dumps(rows, allow_nan=False, indent=2) + ";\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("example", choices=[*EXAMPLES, "rebuild"])
    args = parser.parse_args(argv)
    if args.example == "rebuild":
        OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
    else:
        print(json.dumps(EXAMPLES[args.example](), allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
