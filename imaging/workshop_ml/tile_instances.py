"""Merge instance proposals across overlapping image tiles without loading a detector."""

from collections import defaultdict
from dataclasses import dataclass

import numpy as np


@dataclass
class Instance:
    label: int
    score: float
    box: tuple[int, int, int, int]
    tile: tuple[int, int]
    mask: np.ndarray | None


def overlap(a, b):
    ax, ay, ar, ab = a.box
    bx, by, br, bb = b.box
    x, y, r, bottom = max(ax, bx), max(ay, by), min(ar, br), min(ab, bb)
    if x >= r or y >= bottom:
        return 0
    if a.mask is None:
        intersection = (r - x) * (bottom - y)
        union = (ar - ax) * (ab - ay) + (br - bx) * (bb - by) - intersection
    else:
        intersection = np.count_nonzero(
            a.mask[y - ay : bottom - ay, x - ax : r - ax]
            & b.mask[y - by : bottom - by, x - bx : r - bx]
        )
        union = np.count_nonzero(a.mask) + np.count_nonzero(b.mask) - intersection
    return intersection / union


def deduplicate(instances, threshold, tile_size):
    """Match only between tiles and within one class. Preserve neighbors from the same tile."""
    grid = defaultdict(list)
    accepted = []
    observed_in = []
    for obj in sorted(instances, key=lambda detection: -detection.score):
        lft, top, right, bottom = obj.box
        cells = [
            (obj.label, x, y)
            for x in range(lft // tile_size, (right - 1) // tile_size + 1)
            for y in range(top // tile_size, (bottom - 1) // tile_size + 1)
        ]
        nearby = {idx for cell in cells for idx in grid[cell] if obj.tile not in observed_in[idx]}
        matches = [(overlap(obj, accepted[idx]), idx) for idx in nearby]
        best, idx = max(matches, default=(0, -1))
        if best >= threshold:
            observed_in[idx].add(obj.tile)
            continue
        for cell in cells:
            grid[cell].append(len(accepted))
        accepted.append(obj)
        observed_in.append({obj.tile})
    return accepted
