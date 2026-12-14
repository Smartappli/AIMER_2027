"""Encode a real-valued array before aggregation. No encryption takes place here."""

import numpy as np

SCALE = 1 << 20


def encode(values):
    values = np.asarray(values, dtype=np.float64)
    if not np.isfinite(values).all() or np.any(np.abs(values) > 32):
        raise ValueError("Parameter out of fixed-point range")
    return np.rint(values * SCALE).astype("<i8")
