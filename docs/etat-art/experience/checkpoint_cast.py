"""Verify the stored float32 checkpoint after opening a three-party synthetic BGV sum."""

import argparse
import hashlib
import json
import os
import platform
import struct
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from benchmarks.secure_aggregation import half_steps, run_case
from safetensors import safe_open
from safetensors.torch import save_file
from workshop_ml.secure_protocol import protocol_profile
from workshop_ml.secure_round import SCALE, check_sum


def nearest_binary32(value):
    """Round a bounded rational coordinate to the nearest binary32 value, ties to even."""
    if not value:
        return value
    magnitude = abs(value)
    exponent = magnitude.numerator.bit_length() - magnitude.denominator.bit_length()
    if magnitude < Fraction(2) ** exponent:
        exponent -= 1
    step = Fraction(2) ** max(-149, exponent - 23)
    return round(value / step) * step


def measure(root, count, samples):
    case = run_case(root, protocol_profile(count), list(samples))
    weights = [min(n, sum(samples) - n) for n in samples]
    if weights != case["effective_weights"]:
        raise ValueError("Unexpected site weights")
    ticks = np.stack([half_steps(count, site) for site in range(len(samples))])
    paths = []
    for site, (site_ticks, size) in enumerate(zip(ticks, samples, strict=True)):
        tensor = torch.from_numpy((site_ticks / (2 * SCALE)).astype(np.float32))
        path = root / f"candidate-{site}.safetensors"
        save_file({"coordinates": tensor}, path, metadata={"training_examples": str(size)})
        paths.append(path)
    params = {"coordinates": torch.zeros(count, dtype=torch.float32)}
    parent = root / "parent.safetensors"
    save_file(params, parent)
    opened = root / "opened"
    destination = root / "published.safetensors"
    check_sum(parent, paths, params, weights, opened, destination, samples)
    with safe_open(destination, framework="pt") as f:
        saved = f.get_tensor("coordinates")
        if saved.dtype != torch.float32 or f.metadata()["training_examples"] != str(sum(samples)):
            raise ValueError("Stored dtype or training sample count differs from the fixture")
    with opened.open("rb") as stream:
        if stream.read(8) != struct.pack("<Q", count):
            raise ValueError("Unexpected opened vector length")
        numerators = np.fromfile(stream, dtype="<i8")
    weighted_ticks = np.asarray(weights, dtype=np.int64) @ ticks
    denominator = SCALE * sum(weights)
    half_step = Fraction(1, 2 * SCALE)
    pre_max = cast_max = post_max = Fraction(0)
    cast_changed = over_half_step = different_float32 = 0
    for numerator, tick_sum, value in zip(numerators, weighted_ticks, saved.tolist(), strict=True):
        opened_mean = Fraction(int(numerator), denominator)
        input_mean = Fraction(int(tick_sum), 2 * denominator)
        actual = Fraction.from_float(value)
        if actual != nearest_binary32(opened_mean):
            raise ValueError("Stored coordinate differs from the exact ties-to-even oracle")
        cast_error = abs(actual - opened_mean)
        post_error = abs(actual - input_mean)
        pre_max = max(pre_max, abs(opened_mean - input_mean))
        cast_max = max(cast_max, cast_error)
        post_max = max(post_max, post_error)
        cast_changed += cast_error != 0
        over_half_step += post_error > half_step
        different_float32 += actual != nearest_binary32(input_mean)
    if pre_max > half_step:
        raise ValueError("Pre-cast error exceeded the fixed-point bound")
    return {
        "coordinates": count,
        "sample_counts": samples,
        "effective_weights": weights,
        "verified_checkpoint_coordinates": saved.numel(),
        "max_pre_cast_error": str(pre_max),
        "max_cast_only_error": str(cast_max),
        "max_post_cast_error": str(post_max),
        "coordinates_changed_by_cast": cast_changed,
        "coordinates_above_half_step_after_cast": over_half_step,
        "coordinates_different_from_float32_input_mean": different_float32,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    profile = protocol_profile(1)
    if profile["arithmetic"]["scale"] != SCALE:
        raise ValueError("Helper and Python scales differ")
    slots = profile["parameters"]["slots"]
    cases = []
    for count in (slots - 1, slots, slots + 1):
        for samples in ([1, 1, 1], [1_000_000, 1, 2], [1_000_000] * 3):
            with TemporaryDirectory() as folder:
                cases.append(measure(Path(folder), count, samples))
    report = {
        "implementation_reference": "12c704563a03712754183a9a54dea7406f51ac91",
        "fixture": "three-site-half-step-float32-v1",
        "checkpoint_dtype": "float32",
        "scale": SCALE,
        "helper_sha256": hashlib.sha256(Path(os.environ["AIMER_FHE_BIN"]).read_bytes()).hexdigest(),
        "runtime": {
            "python": platform.python_version(),
            "torch": str(torch.__version__),
            "numpy": np.__version__,
            "architecture": platform.machine(),
        },
        "cases": cases,
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
