"""Verify and measure the three-site BGV circuit on synthetic packed coordinates."""

import argparse
import os
import platform
import shutil
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np
import torch

from benchmarks.reporting import commit_id, write
from workshop_ml.averaging import capped_weights
from workshop_ml.quality_data import file_hash
from workshop_ml.secure_protocol import crypto, protocol_profile
from workshop_ml.secure_round import SCALE, fixed


def half_steps(count, site):
    """Signed inputs in units of half a quantization step, exactly representable in float32."""
    i = np.arange(count, dtype=np.int64)
    ticks = ((site + 3) * 65537 * i + (site + 1) * 786433) % (8 * SCALE + 1) - 4 * SCALE
    ticks[:6] = [64 * SCALE, -64 * SCALE, 1, -1, 3, -3]
    ticks[-1] = (1, -3, 5)[site]
    return ticks


def verify_opened(path, expected, weighted_ticks, total_weight):
    with path.open("rb") as source:
        if source.read(8) != struct.pack("<Q", expected.size):
            raise ValueError("Unexpected opened coordinate count")
        actual = np.fromfile(source, dtype="<i8", count=expected.size)
        if source.read(1):
            raise ValueError("Trailing bytes after opened coordinates")
    if not np.array_equal(actual, expected):
        raise ValueError("Opened numerator differs from the independent integer reference")
    # Compare against the exact, unquantized synthetic inputs in integer half-steps.
    error_ticks = int(np.abs(2 * actual - weighted_ticks).max())
    if error_ticks > total_weight:
        raise ValueError("Mean exceeds half a quantization step before the model dtype cast")
    return error_ticks / (2 * SCALE * total_weight)


def run_case(root, profile, samples):
    count = profile["packing"]["coordinates"]
    weights = capped_weights(samples)
    expected = np.zeros(count, dtype=np.int64)
    weighted_ticks = np.zeros(count, dtype=np.int64)
    sites = [root / name for name in ("alpha", "beta", "gamma")]
    durations = {}

    def run(phase, operation, *args):
        start = perf_counter()
        crypto(operation, *args)
        elapsed = perf_counter() - start
        durations[phase] = durations.get(phase, 0.0) + elapsed

    seed = root / "round-seed"
    seed.write_bytes(os.urandom(32))
    for site in sites:
        site.mkdir()
        run("collective_key", "keyshare", seed, site / "private", site / "public-share")
    key = root / "public-key"
    run("collective_key", "collect-key", seed, *(s / "public-share" for s in sites), key)

    for index, (site, weight) in enumerate(zip(sites, weights, strict=True)):
        ticks = half_steps(count, index)
        # Round n/2 to its nearest even integer, independently of the NumPy encoder.
        nearest_even = ticks // 2 + (ticks % 4 == 3)
        expected += nearest_even * weight
        weighted_ticks += ticks * weight
        values = torch.from_numpy((ticks / (2 * SCALE)).astype(np.float32))
        with (site / "input").open("xb") as target:
            target.write(struct.pack("<Q", count))
            target.write(fixed(values).tobytes())
        run("encrypt", "encrypt", key, site / "input", site / "cipher")
    aggregate = root / "sum"
    run(
        "weighted_sum",
        "sum",
        ",".join(map(str, weights)),
        *(s / "cipher" for s in sites),
        aggregate,
    )
    for site in sites:
        run("decryption_shares", "partial", site / "private", aggregate, site / "share")
    opened = root / "opened"
    run("open", "open", aggregate, *(s / "share" for s in sites), opened)
    error = verify_opened(opened, expected, weighted_ticks, sum(weights))

    streams = {
        "fixed_point": [opened, *(s / "input" for s in sites)],
        "ciphertext": [aggregate, *(s / "cipher" for s in sites)],
        "decryption_share": [s / "share" for s in sites],
    }
    sizes = {}
    for name, paths in streams.items():
        measured = {p.stat().st_size for p in paths}
        if measured != {profile["wire_bytes"][name]}:
            raise ValueError(f"{name} size differs from the native profile")
        sizes[name] = measured.pop()
    return {
        "coordinates": count,
        "chunks": profile["packing"]["chunks"],
        "sample_counts": samples,
        "effective_weights": weights,
        "verified_numerators": count,
        "max_abs_verified_numerator": int(np.abs(expected).max()),
        "max_abs_mean_error_before_cast": error,
        "measured_bytes_per_stream": sizes,
        "phase_seconds": durations,
    }


def evaluate():
    helper = shutil.which(os.environ.get("AIMER_FHE_BIN", "aimer-fhe"))
    if helper is None:
        raise FileNotFoundError("Set AIMER_FHE_BIN to the compiled BGV helper")
    helper_digest = file_hash(helper)
    profile = protocol_profile(1)
    slots = profile["parameters"]["slots"]
    if profile["arithmetic"]["scale"] != SCALE:
        raise ValueError("Native profile and Python quantization scale differ")
    cases = []
    for count, samples in (
        (slots - 1, [1, 1, 1]),
        (slots, [1_000_000, 1, 2]),
        (slots + 1, [1_000_000, 1_000_000, 1_000_000]),
    ):
        with TemporaryDirectory() as folder:
            cases.append(run_case(Path(folder), protocol_profile(count), samples))
    return {
        "commit": commit_id(),
        "fixture": "three-site-half-step-float32-v1",
        "runtime": {
            "system": platform.system(),
            "architecture": platform.machine(),
            "helper_sha256": helper_digest,
        },
        "protocol": {k: profile[k] for k in ("version", "scheme", "parameters", "arithmetic")},
        "cases": cases,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=Path("reports/secure-aggregation/run.json"))
    args = cli.parse_args()
    report = evaluate()
    write(args.output, report)
    for case in report["cases"]:
        print(f"{case['verified_numerators']} exact numerators across {case['chunks']} chunk(s)")


if __name__ == "__main__":
    main()
