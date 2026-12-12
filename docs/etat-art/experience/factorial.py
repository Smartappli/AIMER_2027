"""Reproduce the crossed three-site experiment against the pinned imaging checkout."""

import argparse
import hashlib
import json
import os
import platform
import random
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from benchmarks.secure_aggregation import half_steps, run_case
from workshop_ml.secure_protocol import protocol_profile
from workshop_ml.secure_round import SCALE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    profile = protocol_profile(1)
    slots = profile["parameters"]["slots"]
    weights = [(1, 1, 1), (1_000_000, 1, 2), (1_000_000,) * 3]
    schedule = list(product(range(1, 4), [slots - 1, slots, slots + 1], weights))
    random.Random(20261212).shuffle(schedule)
    results = []
    for repetition, count, samples in schedule:
        with TemporaryDirectory() as folder:
            row = run_case(Path(folder), protocol_profile(count), list(samples))
        total = sum(samples)
        capped = [min(n, total - n) for n in samples]
        if row["effective_weights"] != capped:
            raise ValueError("Effective weights disagree with the policy specification")
        # Compare the two real-valued means on exactly the same pre-quantization coordinates.
        ticks = np.stack([half_steps(count, site) for site in range(3)])
        values = ticks.astype(np.float64) / (2 * SCALE)
        difference = np.average(values, axis=0, weights=capped) - np.average(
            values, axis=0, weights=samples
        )
        row["max_abs_policy_shift"] = float(np.abs(difference).max())
        row["repetition"] = repetition
        results.append(row)
    report = {
        "implementation": "12c704563a03712754183a9a54dea7406f51ac91",
        "protocol": profile,
        "order_seed": 20261212,
        "helper_sha256": hashlib.sha256(Path(os.environ["AIMER_FHE_BIN"]).read_bytes()).hexdigest(),
        "runtime": {
            "python": platform.python_version(),
            "torch": str(torch.__version__),
            "numpy": np.__version__,
            "kernel": platform.release(),
            "architecture": platform.machine(),
        },
        "cases": results,
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
