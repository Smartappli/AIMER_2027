"""Compare two sets of binary masks locally on the same cases, with equal patient weights."""

import argparse
import json
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from statistics import fmean

import numpy as np

from .images import open_image
from .input_profile import local_file, read_cases
from .mask_metrics import (
    RESAMPLES,
    SEED,
    checked_image,
    overlap_counts,
    percentile_interval,
    resampled_means,
)

STATES = ("empty", "disjoint", "overlap")


def prediction_state(area, intersection):
    if not area:
        return "empty"
    return "overlap" if intersection else "disjoint"


def paired_interval(differences):
    """Resample whole patient differences. Never resample tiles or the models separately."""
    if len(differences) < 2:
        return None, "fewer_than_two_patients"
    if min(differences) == max(differences):
        return None, "constant_paired_difference"
    return percentile_interval(resampled_means(differences)), None


def summarize(group):
    # A patient with many examinations has the same weight as a patient with one.
    pairs = [
        (fmean(a for a, _ in scores), fmean(b for _, b in scores)) for scores in group.values()
    ]
    differences = [b - a for a, b in pairs]
    interval, reason = paired_interval(differences)
    return {
        "cases": sum(map(len, group.values())),
        "patients": len(pairs),
        "baseline": fmean(a for a, _ in pairs) if pairs else None,
        "candidate": fmean(b for _, b in pairs) if pairs else None,
        "candidate_minus_baseline": fmean(differences) if pairs else None,
        "difference_ci95": interval,
        "interval_unavailable": reason,
    }


def compare(manifest):
    root = manifest.parent.resolve()
    cases = read_cases(manifest)
    groups = {"positive": defaultdict(list), "negative": defaultdict(list)}
    no_overlap = defaultdict(list)
    transitions = {a: dict.fromkeys(STATES, 0) for a in STATES}
    seen = set()
    for case in cases:
        patient, path = checked_image(root, case, seen)
        with ExitStack() as stack:
            image = stack.enter_context(open_image(path))
            paths = [local_file(root, case.get(key)) for key in ("mask", "baseline", "candidate")]
            if any(paths[0].samefile(prediction) for prediction in paths[1:]):
                raise ValueError("Do not reuse the reference mask as a prediction")
            masks = [stack.enter_context(open_image(file, mask=True)) for file in paths]
            truth, areas, intersections = overlap_counts(image, *masks)
        if not truth:
            groups["negative"][patient].append([int(area > 0) for area in areas])
            continue

        # Classify the complete case once, after accumulating every tile and plane.
        predictions = list(zip(areas, intersections, strict=True))
        before, after = (prediction_state(area, hit) for area, hit in predictions)
        transitions[before][after] += 1
        no_overlap[patient].append([int(hit == 0) for hit in intersections])
        groups["positive"][patient].append([2 * hit / (truth + area) for area, hit in predictions])

    return {
        "version": 2,
        "cases": len(cases),
        "patients": len(groups["positive"].keys() | groups["negative"].keys()),
        "aggregation": "mean_of_patient_means",
        "bootstrap": {
            "unit": "paired_patient",
            "method": "percentile",
            "resamples": RESAMPLES,
            "seed": SEED,
            "numpy": np.__version__,
        },
        "dice_on_positive_cases": summarize(groups["positive"]),
        "no_overlap_fraction_on_positive_cases": summarize(no_overlap),
        "positive_case_transitions": {
            "unit": "case",
            "rows": "baseline",
            "columns": "candidate",
            "counts": transitions,
        },
        "false_positive_fraction_on_negative_cases": summarize(groups["negative"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Local paired evaluation manifest")
    args = parser.parse_args(argv)
    print(json.dumps(compare(args.manifest), allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
