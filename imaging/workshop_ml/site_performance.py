"""Patient-weighted binary segmentation measures for two independent time periods."""

import re
from collections import defaultdict
from statistics import fmean

from .images import open_image
from .input_profile import local_file
from .mask_metrics import overlap_counts

METRICS = (
    "dice_on_positive_cases",
    "no_overlap_fraction_on_positive_cases",
    "false_positive_fraction_on_negative_cases",
)


def matching_protocol(reference, current):
    """Check declared identifiers, without claiming to attest the prediction files."""
    for name in ("checkpoint_sha256", "protocol_sha256"):
        value = reference.get(name)
        if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
            return False
        if current.get(name) != value:
            return False
    return True


def measure(root, case, image):
    """Classify a complete case only after pooling every tile and plane."""
    # Compare like paths even if Windows supplied a short name for the study directory.
    root = root.resolve(strict=True)
    source = local_file(root, case.get("image"))
    mask = local_file(root, case.get("mask"))
    prediction = local_file(root, case.get("prediction"))
    if mask.samefile(prediction) or source.samefile(mask) or source.samefile(prediction):
        raise ValueError("Use separate files for the image, reference and prediction.")
    with open_image(mask, mask=True) as truth, open_image(prediction, mask=True) as output:
        area, (size,), (intersection,) = overlap_counts(image, truth, output)
    if not area:
        return None, None, int(size > 0)
    return 2 * intersection / (area + size), int(intersection == 0), None


def _period(rows, index):
    patients = defaultdict(list)
    for patient, scores in rows:
        value = scores[index]
        if value is not None:
            patients[patient].append(value)
    return {
        "patients": len(patients),
        "cases": sum(map(len, patients.values())),
        "mean": fmean(fmean(group) for group in patients.values()) if patients else None,
    }


def summarize(before, after):
    """Keep denominators separate for positive and negative references."""
    result = {}
    for index, name in enumerate(METRICS):
        reference, current = _period(before, index), _period(after, index)
        change = None
        if reference["patients"] and current["patients"]:
            change = current["mean"] - reference["mean"]
        result[name] = {"reference": reference, "current": current, "change": change}
    return result
