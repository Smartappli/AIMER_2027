"""Compare two sets of binary masks locally on the same cases, with equal patient weights."""

import argparse
import hashlib
import json
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from statistics import fmean

import numpy as np

from .images import binary_mask, open_image, windows
from .input_profile import local_file, read_cases

SEED = 2027
RESAMPLES = 2000


def case_scores(image, reference, baseline, candidate):
    """Compute one score per case across all native tiles and planes."""
    masks = (reference, baseline, candidate)
    if min(image.width, image.height, image.planes) < 1 or not all(
        image.same_grid(mask) for mask in masks
    ):
        raise ValueError("Image and masks must share a non-empty grid")
    encodings = [set() for _ in masks]
    truth = 0
    intersections = [0, 0]
    predicted = [0, 0]
    for window in windows(image):
        tiles = []
        for mask, levels in zip(masks, encodings, strict=True):
            pixels = mask.region(*window)
            levels.update(np.unique(pixels).tolist())
            if not (levels <= {0, 1} or levels <= {0, 255}):
                raise ValueError("Expected binary masks encoded as 0/1 or 0/255")
            tiles.append(binary_mask(pixels))
        expected, *outputs = tiles
        truth += int(expected.sum())
        for i, output in enumerate(outputs):
            predicted[i] += int(output.sum())
            intersections[i] += int((output & expected).sum())
    if not truth:
        return "negative", [int(area > 0) for area in predicted]
    return "positive", [
        2 * hit / (truth + area) for hit, area in zip(intersections, predicted, strict=True)
    ]


def paired_interval(differences):
    """Resample whole patient differences. Never resample tiles or the models separately."""
    if len(differences) < 2:
        return None, "fewer_than_two_patients"
    if min(differences) == max(differences):
        return None, "constant_paired_difference"
    values = np.asarray(sorted(differences))
    rng = np.random.default_rng(SEED)
    distribution = [rng.choice(values, size=values.size).mean() for _ in range(RESAMPLES)]
    return np.quantile(distribution, [0.025, 0.975], method="linear").tolist(), None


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
    seen = set()
    for case in cases:
        patient = case.get("patient")
        if not isinstance(patient, str) or not patient.strip():
            raise ValueError("Every case requires a patient pseudonym")
        path = local_file(root, case.get("image"))
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").digest()
        if digest in seen:
            raise ValueError("Repeated input image in evaluation set")
        seen.add(digest)
        with ExitStack() as stack:
            image = stack.enter_context(open_image(path))
            paths = [local_file(root, case.get(key)) for key in ("mask", "baseline", "candidate")]
            if any(paths[0].samefile(prediction) for prediction in paths[1:]):
                raise ValueError("Do not reuse the reference mask as a prediction")
            masks = [stack.enter_context(open_image(file, mask=True)) for file in paths]
            stratum, scores = case_scores(image, *masks)
        groups[stratum][patient.strip()].append(scores)

    return {
        "version": 1,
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
        "false_positive_fraction_on_negative_cases": summarize(groups["negative"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Local paired evaluation manifest")
    args = parser.parse_args(argv)
    print(json.dumps(compare(args.manifest), allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
