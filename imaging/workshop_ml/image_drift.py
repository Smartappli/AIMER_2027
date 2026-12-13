"""Compare decoded image intensity and contrast between two local patient cohorts."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean

import numpy as np
from scipy.stats import wasserstein_distance

from .images import open_image, windows
from .input_profile import read_cases
from .mask_metrics import checked_image


class ComparisonError(ValueError):
    """Fixed diagnostic safe to show without paths, pseudonyms or reader metadata."""


def _measure(image, expected):
    """Merge tile moments across the entire image before calculating contrast."""
    if min(image.height, image.width, image.planes) < 1:
        raise ComparisonError("Expected a non-empty image grid.")
    count = 0
    for z, x, y, width, height in windows(image):
        tile = np.asarray(image.region(z, x, y, width, height))
        if tile.shape not in ((height, width), (height, width, 3)) or tile.dtype.kind not in "biuf":
            raise ComparisonError("Expected a grayscale or RGB image.")
        channels = ("gray",) if tile.ndim == 2 else ("red", "green", "blue")
        layout = (image.format, tile.dtype.name, channels)
        if expected is not None and layout != expected:
            raise ComparisonError("Use one image format, decoded data type and channel layout.")
        expected = layout
        values = tile.reshape(-1, len(channels)).astype(np.float64)
        if not np.isfinite(values).all():
            raise ComparisonError("Image values must be finite.")

        # Pool centered sums of squares, including differences between tile means.
        n = len(values)
        center = values.mean(axis=0)
        squared = ((values - center) ** 2).sum(axis=0)
        if count == 0:
            mean, m2 = center, squared
        else:
            delta = center - mean
            m2 += squared + delta**2 * (count * n / (count + n))
            mean += delta * (n / (count + n))
        count += n
    return expected, np.stack((mean, np.sqrt(m2 / count)), axis=1)


def _cohort(manifest, seen, layout):
    cases = read_cases(manifest)
    root = manifest.parent.resolve()
    groups = defaultdict(list)
    for case in cases:
        try:
            patient, path = checked_image(root, case, seen)
        except (OSError, ValueError) as exc:
            raise ComparisonError(
                "Each case needs a patient pseudonym and a readable, distinct local image file."
            ) from exc
        with open_image(path) as image:
            layout, measures = _measure(image, layout)
        groups[patient].append(measures)

    # fmean uses accurate summation even when the case order changes.
    patients = np.stack([np.apply_along_axis(fmean, 0, rows) for rows in groups.values()])
    counts = {"patients": len(groups), "cases": len(cases)}
    return patients, counts, set(groups), layout


def _difference(reference, current):
    before, after = fmean(reference), fmean(current)
    return {
        "reference_mean": before,
        "current_mean": after,
        "change": after - before,
        "wasserstein": float(wasserstein_distance(reference, current)),
    }


def compare(reference, current):
    """Compare distributions of patient-level summaries in native decoded units."""
    seen = set()
    with np.errstate(over="raise", invalid="raise"):
        before, ref_counts, ref_ids, layout = _cohort(reference, seen, None)
        after, cur_counts, cur_ids, _ = _cohort(current, seen, layout)
        if ref_ids & cur_ids:
            raise ComparisonError("The two cohorts share a patient pseudonym.")
        image_format, dtype, channels = layout
        summary = {
            channel: {
                metric: _difference(before[:, i, j], after[:, i, j])
                for j, metric in enumerate(("intensity", "contrast"))
            }
            for i, channel in enumerate(channels)
        }
    return {
        "version": 1,
        "format": image_format,
        "dtype": dtype,
        "aggregation": "mean_of_patient_means",
        "reference": ref_counts,
        "current": cur_counts,
        "channels": summary,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="Local reference manifest")
    parser.add_argument("current", type=Path, help="Local manifest to compare")
    args = parser.parse_args(argv)
    try:
        report = compare(args.reference, args.current)
        output = json.dumps(report, allow_nan=False, indent=2)
    except ComparisonError as exc:
        parser.error(str(exc))
    except Exception:
        # Reader errors can contain private paths or DICOM tags.
        parser.error("Cannot compare cohorts. Check the manifests and decoded image values.")
    print(output)


if __name__ == "__main__":
    main()
