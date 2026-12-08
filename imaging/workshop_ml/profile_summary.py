"""Validate a site's aggregate profile before deriving public catalogue descriptors."""

import json

from .descriptors import EXPECTED_ANNOTATIONS, FORMATS

LABELS = ("masks", "image_labels", "instances")
DIMENSIONS = ("width", "height", "planes")


def decode(raw):
    def unique(items):
        fields = dict(items)
        if len(fields) != len(items):
            raise ValueError("Duplicate profile field")
        return fields

    if len(raw) > 4096:
        raise ValueError("Profile too large")
    report = json.loads(raw, object_pairs_hook=unique)
    if (
        not isinstance(report, dict)
        or set(report)
        != {"version", "images", "formats", "annotations", "dimensions", "misaligned_masks"}
        or type(report["version"]) is not int
        or report["version"] != 1
    ):
        raise ValueError("Invalid input profile")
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
    return report


def assess(report, goal):
    annotation = EXPECTED_ANNOTATIONS[goal]
    present = report["annotations"][annotation]
    formats = [fmt for fmt, count in report["formats"].items() if count]
    result = {"annotations": annotation if present else "none"}
    if len(formats) == 1:
        result["format"] = formats[0]
    if len(formats) != 1:
        state = "mixed_format"
    elif goal == "segmentation" and report["misaligned_masks"]:
        state = "mask_grid"
    elif present == 0:
        state = "missing"
    elif present != report["images"]:
        state = "partial"
    else:
        state = "ready"
    return {**result, "data_status": state}
