"""Compare decoded image intensity and contrast between two local patient cohorts."""

import argparse
import json
import logging
import math
import warnings
from collections import defaultdict
from contextlib import ExitStack, contextmanager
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
    image_format = "dicom" if image.is_dicom else image.format
    count = 0
    for z, x, y, width, height in windows(image):
        tile = np.asarray(image.region(z, x, y, width, height))
        if tile.shape not in ((height, width), (height, width, 3)) or tile.dtype.kind not in "biuf":
            raise ComparisonError("Expected a grayscale or RGB image.")
        channels = ("gray",) if tile.ndim == 2 else ("red", "green", "blue")
        layout = (image_format, tile.dtype.name, channels)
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


def _review(report, limits):
    """Apply only the local limits requested by the caller, in decoded units."""
    findings = []
    minimum = limits.get("min_patients")
    if minimum is not None:
        for cohort in ("reference", "current"):
            if report[cohort]["patients"] < minimum:
                findings.append(f"{cohort}.patients")
    for channel, metrics in report["channels"].items():
        for name, summary in metrics.items():
            maximum = limits.get(f"max_{name}_w1")
            distance = summary["wasserstein"]
            # Empirical weights such as 1/3 can round an exact equality up.
            # A relative tolerance leaves a zero limit strict at any scale.
            if (
                maximum is not None
                and distance > maximum
                and not math.isclose(distance, maximum, rel_tol=8 * math.ulp(1.0), abs_tol=0.0)
            ):
                findings.append(f"{channel}.{name}")
    return {"limits": limits, "outside_limits": findings}


@contextmanager
def _private_reader_diagnostics():
    """Keep decoder warnings containing paths or raw tags out of the CLI output."""
    warned = False

    def redact(record):
        nonlocal warned
        warned |= record.levelno >= logging.WARNING
        return False

    # pydicom can log a tag value before issuing the corresponding Python warning.
    with ExitStack() as stack, warnings.catch_warnings(action="error"):
        for name in ("pydicom", "nibabel.global"):
            logger = logging.getLogger(name)
            logger.addFilter(redact)
            stack.callback(logger.removeFilter, redact)
        try:
            yield
        except Warning:
            warned = True
    if warned:
        raise ComparisonError("An image reader reported a warning. Check the source files.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False, exit_on_error=False)
    parser.add_argument("reference", type=Path, help="Local reference manifest")
    parser.add_argument("current", type=Path, help="Local manifest to compare")
    parser.add_argument("--min-patients", type=int, help="Minimum patients in each cohort")
    parser.add_argument(
        "--max-intensity-w1", type=float, help="Maximum intensity distance per channel"
    )
    parser.add_argument(
        "--max-contrast-w1", type=float, help="Maximum contrast distance per channel"
    )
    try:
        args = parser.parse_args(argv)
    except argparse.ArgumentError:
        parser.error("Invalid arguments. See --help for usage.")
    if args.min_patients is not None and args.min_patients < 1:
        parser.error("--min-patients must be positive")
    for value in (args.max_intensity_w1, args.max_contrast_w1):
        if value is not None and (not math.isfinite(value) or value < 0):
            parser.error("Distance limits must be finite and nonnegative")
    limits = {
        key: value
        for key, value in (
            ("min_patients", args.min_patients),
            ("max_intensity_w1", args.max_intensity_w1),
            ("max_contrast_w1", args.max_contrast_w1),
        )
        if value is not None
    }
    try:
        with _private_reader_diagnostics():
            report = compare(args.reference, args.current)
        if limits:
            report["review"] = _review(report, limits)
        output = json.dumps(report, allow_nan=False, indent=2)
    except ComparisonError as exc:
        parser.error(str(exc))
    except Exception:
        # Reader errors can contain private paths or DICOM tags.
        parser.error("Cannot compare cohorts. Check the manifests and decoded image values.")
    print(output)
    if limits and report["review"]["outside_limits"]:
        names = ", ".join(report["review"]["outside_limits"])
        parser.exit(3, f"Outside local limits: {names}.\n")


if __name__ == "__main__":
    main()
