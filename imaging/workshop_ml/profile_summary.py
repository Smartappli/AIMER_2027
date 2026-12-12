"""Validate a site's aggregate profile before deriving public catalogue descriptors."""

import json
from itertools import combinations

from .descriptors import ANNOTATIONS, EXPECTED_ANNOTATIONS, FORMATS

LABELS = ("masks", "image_labels", "instances")
DIMENSIONS = ("width", "height", "planes")
PARTITIONS = ("train", "validation", "test")
MAX_PROFILE_BYTES = 4096


def partition_pairs(partitions):
    return combinations((name for name in PARTITIONS if name in partitions), 2)


def unique_fields(items):
    fields = dict(items)
    if len(fields) != len(items):
        raise ValueError("Duplicate field")
    return fields


def validate_partitions(partitions, overlaps, training_images):
    if (
        not isinstance(partitions, dict)
        or set(partitions) - set(PARTITIONS)
        or "train" not in partitions
        or len(partitions) < 2
    ):
        raise ValueError("Invalid partition selection")
    for counts in partitions.values():
        if (
            not isinstance(counts, dict)
            or counts.keys() != {"cases", "patients", "missing"}
            or any(type(v) is not int for v in counts.values())
        ):
            raise ValueError("Invalid partition counts")
        cases, patients, missing = counts["cases"], counts["patients"], counts["missing"]
        if (
            not 1 <= cases <= 2**31 - 1
            or not 0 <= missing <= cases
            or not 0 <= patients <= cases - missing
            or (patients == 0) != (missing == cases)
        ):
            raise ValueError("Inconsistent partition counts")
    if partitions["train"]["cases"] != training_images:
        raise ValueError("Invalid training partition size")
    validate_overlaps(partitions, overlaps, "patients")


def validate_overlaps(partitions, overlaps, bound_field):
    pairs = {f"{a}_{b}": (a, b) for a, b in partition_pairs(partitions)}
    if not isinstance(overlaps, dict) or overlaps.keys() != pairs.keys():
        raise ValueError("Invalid partition comparison")
    for pair, (a, b) in pairs.items():
        n = overlaps[pair]
        bound = min(partitions[a][bound_field], partitions[b][bound_field])
        if type(n) is not int or not 0 <= n <= bound:
            raise ValueError("Invalid partition overlap")
    if len(partitions) == 3:
        # Elements shared by two intersections must also occur in the third.
        for name, counts in partitions.items():
            intersections = sum(overlaps[key] for key, pair in pairs.items() if name in pair)
            if intersections - counts[bound_field] > min(overlaps.values()):
                raise ValueError("Inconsistent three-partition overlap")


def decode(raw):
    if len(raw) > MAX_PROFILE_BYTES:
        raise ValueError("Profile too large")
    report = json.loads(raw, object_pairs_hook=unique_fields)
    fields = {"version", "images", "formats", "annotations", "dimensions", "misaligned_masks"}
    if (
        not isinstance(report, dict)
        or type(report.get("version")) is not int
        or report["version"] not in (1, 2, 3)
    ):
        raise ValueError("Invalid input profile")
    if report["version"] >= 2:
        fields.update(("partitions", "overlaps"))
    if report["version"] == 3:
        fields.add("file_overlaps")
    if report.keys() != fields:
        raise ValueError("Invalid input profile fields")
    n = report["images"]
    if type(n) is not int or not 1 <= n <= 2**31 - 1:
        raise ValueError("Invalid image total")
    for group, keys in (("annotations", LABELS), ("formats", FORMATS)):
        counts = report[group]
        if (
            not isinstance(counts, dict)
            or set(counts) != set(keys)
            or any(type(v) is not int or not 0 <= v <= n for v in counts.values())
        ):
            raise ValueError("Invalid profile counts")
    errors = report["misaligned_masks"]
    if (
        sum(report["formats"].values()) != n
        or type(errors) is not int
        or not 0 <= errors <= report["annotations"]["masks"]
    ):
        raise ValueError("Inconsistent profile totals")
    sizes = report["dimensions"]
    if (
        not isinstance(sizes, dict)
        or set(sizes) != set(DIMENSIONS)
        or any(
            not isinstance(pair, list)
            or len(pair) != 2
            or any(type(v) is not int for v in pair)
            or not 1 <= pair[0] <= pair[1] <= 2**31 - 1
            for pair in sizes.values()
        )
    ):
        raise ValueError("Invalid dimension ranges")
    if report["version"] >= 2:
        validate_partitions(report["partitions"], report["overlaps"], n)
    if report["version"] == 3:
        validate_overlaps(report["partitions"], report["file_overlaps"], "cases")
    return report


def assess(report, goal):
    descriptors, _ = assess_with_coverage(report, goal)
    return descriptors


def assess_with_coverage(report, goal):
    """Keep local observations separate from the catalogue's coarse descriptors."""
    annotation = EXPECTED_ANNOTATIONS[goal]
    present = report["annotations"][annotation]
    formats = [fmt for fmt, count in report["formats"].items() if count]
    result = {"annotations": annotation if present else "none"}
    limitations = []
    if len(formats) == 1:
        result["format"] = formats[0]
    else:
        limitations.append("mixed_format")
    if goal == "segmentation" and report["misaligned_masks"]:
        limitations.append("mask_grid")
    if present < report["images"]:
        limitations.append("partial" if present else "missing")
    result["data_status"] = limitations[0] if limitations else "ready"
    return result, {
        "limitations": limitations,
        "annotation_label": ANNOTATIONS[annotation],
        "annotated": present,
    }
