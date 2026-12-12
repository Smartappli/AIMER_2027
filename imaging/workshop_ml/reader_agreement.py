"""Measure agreement between two independent binary mask readings on the same local cases."""

import argparse
import json
from collections import Counter, defaultdict
from contextlib import ExitStack
from itertools import combinations
from pathlib import Path
from statistics import fmean

import numpy as np

from .images import open_image
from .input_profile import local_file, read_manifest
from .mask_metrics import (
    RESAMPLES,
    SEED,
    checked_image,
    overlap_counts,
    percentile_interval,
    resampled_means,
)

CELLS = ("both_positive", "a_only", "b_only", "both_negative")
MISSING = ("missing_a", "missing_b", "missing_both")


def presence_scores(both, a, b, neither):
    """The off-diagonal cells a and b are disagreements, not errors against a reference."""
    n = both + a + b + neither
    positive = 2 * both + a + b
    negative = 2 * neither + a + b
    expected_discordance = (both + a) * (a + neither) + (both + b) * (b + neither)
    return {
        "observed": (both + neither) / n if n else None,
        "positive": 2 * both / positive if positive else None,
        "negative": 2 * neither / negative if negative else None,
        "cohen_kappa": 2 * (both * neither - a * b) / expected_discordance
        if expected_discordance
        else None,
    }


def estimate(value, patients, distribution):
    result = {"value": value, "ci95": None, "interval_unavailable": None}
    if value is None:
        result["interval_unavailable"] = "undefined_estimate"
    elif patients < 2:
        result["interval_unavailable"] = "fewer_than_two_patients"
    elif None in distribution:
        result["interval_unavailable"] = "undefined_resample"
    elif min(distribution) == max(distribution):
        result["interval_unavailable"] = "constant_resamples"
    else:
        result["ci95"] = percentile_interval(distribution)
    return result


def summarize_presence(groups):
    # Keep all paired cases from a patient together, including disagreements.
    rows = np.array([[groups[p][k] for k in CELLS] for p in sorted(groups)], dtype=np.int64)
    totals = rows.reshape(-1, 4).sum(axis=0).tolist()
    scores = presence_scores(*totals)
    samples = {name: [] for name in scores}
    if len(rows) >= 2:
        rng = np.random.default_rng(SEED)
        for _ in range(RESAMPLES):
            counts = rows[rng.integers(len(rows), size=len(rows))].sum(axis=0).tolist()
            for name, value in presence_scores(*counts).items():
                samples[name].append(value)
    return {
        "cases": sum(totals),
        "patients": len(rows),
        "counts": dict(zip(CELLS, totals, strict=True)),
        **{name: estimate(value, len(rows), samples[name]) for name, value in scores.items()},
    }


def summarize_overlap(groups):
    means = [fmean(scores) for scores in groups.values()]
    n = len(means)
    return {
        "cases": sum(map(len, groups.values())),
        "patients": n,
        "disjoint_cases": sum(scores.count(0) for scores in groups.values()),
        **estimate(fmean(means) if n else None, n, resampled_means(means) if n >= 2 else []),
    }


def compare_case(root, path, case):
    if not {"a", "b"} <= case.keys():
        raise ValueError("Both readings must be listed. Use null for a missing reading.")
    files = [local_file(root, case[k]) for k in ("a", "b") if case[k] is not None]
    if any(left.samefile(right) for left, right in combinations([path, *files], 2)):
        raise ValueError("Use separate files for the source and each reading")
    with ExitStack() as stack:
        image = stack.enter_context(open_image(path))
        masks = [stack.enter_context(open_image(file, mask=True)) for file in files]
        if not masks:
            return "missing_both", None
        first, others, common = overlap_counts(image, *masks)
        if not others:
            return ("missing_a" if case["a"] is None else "missing_b"), None
    if first and others[0]:
        return "both_positive", 2 * common[0] / (first + others[0])
    if first or others[0]:
        return ("a_only" if first else "b_only"), None
    return "both_negative", None


def compare(manifest, *, by_case=False):
    data = read_manifest(manifest)
    readers = data.get("readers")
    if (
        data.get("independent") is not True
        or not isinstance(readers, dict)
        or readers.keys() != {"a", "b"}
        or not all(isinstance(v, str) and v.strip() for v in readers.values())
        or len({v.strip().casefold() for v in readers.values()}) != 2
    ):
        raise ValueError("Declare two distinct reader codes and independent readings")
    root = manifest.parent.resolve()
    seen, patients = set(), set()
    missing = Counter()
    groups = defaultdict(Counter)
    overlap = defaultdict(list)
    rows = []
    for index, case in enumerate(data["cases"], 1):
        patient, path = checked_image(root, case, seen)
        patients.add(patient)
        outcome, dice = compare_case(root, path, case)
        if outcome in MISSING:
            missing[outcome] += 1
        else:
            groups[patient][outcome] += 1
        if dice is not None:
            overlap[patient].append(dice)
        if by_case:
            rows.append({"row": index, "outcome": outcome, "dice_both_positive": dice})
    return {
        "version": 1,
        "independence_declared": True,
        "planned_cases": len(data["cases"]),
        "planned_patients": len(patients),
        "excluded": {key: missing[key] for key in MISSING},
        "presence_by_case": summarize_presence(groups),
        "dice_both_positive_by_patient": summarize_overlap(overlap),
        "bootstrap": {
            "unit": "patient",
            "method": "percentile",
            "resamples": RESAMPLES,
            "seed": SEED,
            "numpy": np.__version__,
        },
        **({"by_case": rows} if by_case else {}),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "--by-case", action="store_true", help="Include local review rows in manifest order"
    )
    args = parser.parse_args(argv)
    print(json.dumps(compare(args.manifest, by_case=args.by_case), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
