"""Common checks and pixel counts for comparisons on a fixed local image grid."""

import hashlib

import numpy as np

from .images import binary_mask, windows
from .input_profile import local_file

SEED = 2027
RESAMPLES = 2000


def checked_image(root, case, seen):
    patient = case.get("patient")
    if not isinstance(patient, str) or not patient.strip():
        raise ValueError("Every case requires a patient pseudonym")
    path = local_file(root, case.get("image"))
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").digest()
    if digest in seen:
        raise ValueError("Repeated input image in evaluation set")
    seen.add(digest)
    return patient.strip(), path


def overlap_counts(image, first, *others):
    """Count all foreground pixels and intersections with the first mask."""
    masks = (first, *others)
    if min(image.width, image.height, image.planes) < 1 or not all(
        image.same_grid(mask) for mask in masks
    ):
        raise ValueError("Image and masks must share a non-empty grid")
    encodings = [set() for _ in masks]
    area = 0
    intersections = [0] * len(others)
    areas = [0] * len(others)
    for window in windows(image):
        tiles = []
        for mask, levels in zip(masks, encodings, strict=True):
            pixels = mask.region(*window)
            levels.update(np.unique(pixels).tolist())
            if not (levels <= {0, 1} or levels <= {0, 255}):
                raise ValueError("Expected binary masks encoded as 0/1 or 0/255")
            tiles.append(binary_mask(pixels))
        expected, *outputs = tiles
        area += int(expected.sum())
        for i, output in enumerate(outputs):
            areas[i] += int(output.sum())
            intersections[i] += int((output & expected).sum())
    return area, areas, intersections


def resampled_means(values):
    """Equal weights for independent patients, with one value per patient."""
    values = np.asarray(sorted(values))
    rng = np.random.default_rng(SEED)
    return [rng.choice(values, size=values.size).mean() for _ in range(RESAMPLES)]


def percentile_interval(distribution):
    return np.quantile(distribution, [0.025, 0.975], method="linear").tolist()
