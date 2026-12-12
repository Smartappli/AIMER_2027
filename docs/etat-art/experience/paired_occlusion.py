"""Check parameter and fill sensitivity of signed occlusion maps on the fixed Kvasir-SEG images."""

import argparse
import json
from pathlib import Path
from statistics import median

import numpy as np
import torch
from held_out_predictions import file_digest, partitions, read_examples, state_digest
from safetensors.torch import load_file
from scipy.stats import rankdata
from workshop_ml.explain import occlusion
from workshop_ml.training import network

REFERENCE = "7586962e09eaa742a1687abd1c0bb7325f18170e7bbba9039dfb9133274109ed"
PAIRS = (
    ("trained_mean", "initial_mean"),
    ("trained_zero", "initial_zero"),
    ("trained_mean", "trained_zero"),
    ("initial_mean", "initial_zero"),
)


def compare(left, right):
    a = np.asarray(left)
    b = np.asarray(right)
    rho = None
    if np.ptp(a) > 0 and np.ptp(b) > 0:
        rho = float(np.corrcoef(rankdata(a), rankdata(b))[0, 1])
    return {
        "spearman": rho,
        "opposite_sign_cells": int(np.count_nonzero(a * b < 0)),
        "common_maximum": bool(np.any((a == a.max()) & (b == b.max()))),
    }


def run(archive, splits, checkpoint):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    reference = Path(__file__).with_name("held-out-predictions.json")
    if file_digest(reference) != REFERENCE:
        raise ValueError("Unexpected frozen Kvasir-SEG report")
    expected = json.loads(reference.read_bytes())["state_sha256"]["capped"]
    if state_digest(checkpoint) != expected:
        raise ValueError("Expected the frozen seed-41 clear capped model")
    ids = partitions(archive, splits)["evaluation"]
    examples = read_examples(archive, {"evaluation": ids})
    torch.manual_seed(41)
    initial = network()
    trained = network()
    trained.load_state_dict(load_file(checkpoint), strict=True)
    records = []
    for uid in ids:
        image, mask = examples[uid]
        scores, maps = {}, {}
        for name, model in (("initial", initial), ("trained", trained)):
            for fill in ("mean", "zero"):
                report, _ = occlusion(model, image, mask.unsqueeze(0), grid=4, baseline=fill)
                scores[name] = report["probability"]
                maps[f"{name}_{fill}"] = [c["probability_drop"] for c in report["cells"]]
        records.append({"id": uid, "roi_pixels": int(mask.sum()), "scores": scores, "maps": maps})
    results = {}
    for a, b in PAIRS:
        rows = [compare(r["maps"][a], r["maps"][b]) for r in records]
        rhos = [r["spearman"] for r in rows if r["spearman"] is not None]
        results[f"{a}_vs_{b}"] = {
            "defined_rank_correlations": len(rhos),
            "median_image_spearman": median(rhos) if rhos else None,
            "opposite_sign_cells": sum(r["opposite_sign_cells"] for r in rows),
            "images_with_common_maximum": sum(r["common_maximum"] for r in rows),
        }
    return {
        "occlusion_revision": "78f17739a08a69ee48887c4d504a9ed029c68a3c",
        "trained_state_sha256": expected,
        "initialization_seed": 41,
        "torch_version": str(torch.__version__),
        "grid": [4, 4],
        "image_count": len(records),
        "uniform_maps": {
            name: sum(int(np.ptp(r["maps"][name]) == 0) for r in records)
            for name in records[0]["maps"]
        },
        "comparisons": results,
        "images": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("splits", type=Path)
    parser.add_argument("capped_model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = run(args.archive, args.splits, args.capped_model)
    args.output.write_bytes((json.dumps(report, indent=2, allow_nan=False) + "\n").encode())


if __name__ == "__main__":
    main()
