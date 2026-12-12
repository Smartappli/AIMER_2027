"""Compare frozen Kvasir-SEG models against REAL-Colon image-level box references."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import torch
from external_false_alerts import TRAINING_REPORT, kvasir_hashes, resized_pixels
from held_out_predictions import SIZE, file_digest, state_digest
from PIL import Image
from prediction_comparison import METHODS
from safetensors.torch import load_file
from workshop_ml.training import network

SAMPLE_SHA256 = "cd2e06e55164ff8a9af5ddf92579828a43b965762253acb2a777e018e48afa99"


def box_grids(frame):
    width, height = frame["source_size"]
    # Map inference-cell centers into half-open source rectangles without floating point.
    xs = (2 * np.arange(SIZE[0]) + 1) * width
    ys = (2 * np.arange(SIZE[1]) + 1) * height
    regions = []
    for annotation in frame["boxes"]:
        x0, y0, x1, y1 = annotation["xyxy"]
        col = (2 * SIZE[0] * x0 <= xs) & (xs < 2 * SIZE[0] * x1)
        row = (2 * SIZE[1] * y0 <= ys) & (ys < 2 * SIZE[1] * y1)
        regions.append(row[:, None] & col[None, :])
    return regions


def score_image(models, x, frame):
    regions = box_grids(frame)
    union = np.logical_or.reduce(regions)
    middle = union.shape[0] // 2, union.shape[1] // 2
    result = {
        **frame,
        "reference_union_pixels": int(union.sum()),
        "center_in_box": bool(union[middle]),
        "boxes_without_grid_center": sum(not region.any() for region in regions),
    }
    masks, methods = {}, {}
    for name, model in models.items():
        logits = model(x)
        if logits.shape != (1, 1, *union.shape) or not torch.isfinite(logits).all():
            raise ValueError(f"{name}: invalid logits for {frame['path']}")
        logits = logits[0, 0].numpy()
        mask = logits > 0
        masks[name] = mask
        methods[name] = {
            "foreground_pixels": int(mask.sum()),
            "foreground_in_boxes": int((mask & union).sum()),
            "box_hits": [bool((mask & region).any()) for region in regions],
            "peak_in_box": bool(union.flat[np.argmax(logits)]),
        }
    result["models"] = methods
    result["mask_changes"] = {
        f"{a}_to_{b}": int(np.count_nonzero(masks[a] != masks[b]))
        for a, b in combinations(METHODS, 2)
    }
    return result


def summarize(rows):
    boxes = sum(len(r["boxes"]) for r in rows)
    models = {}
    for name in METHODS:
        scores = [r["models"][name] for r in rows]
        fg = sum(s["foreground_pixels"] for s in scores)
        inside = sum(s["foreground_in_boxes"] for s in scores)
        models[name] = {
            "foreground_present_frames": sum(s["foreground_pixels"] > 0 for s in scores),
            "frames_with_any_box_hit": sum(any(s["box_hits"]) for s in scores),
            "box_hits": sum(sum(s["box_hits"]) for s in scores),
            "peak_in_box_frames": sum(s["peak_in_box"] for s in scores),
            "foreground_pixels": fg,
            "foreground_outside_boxes": fg - inside,
            "fraction_of_foreground_outside_boxes": (fg - inside) / fg if fg else None,
        }
    return {
        "frames": len(rows),
        "boxes": boxes,
        "distinct_sampled_lesion_ids": len({b["lesion"] for r in rows for b in r["boxes"]}),
        "boxes_without_grid_center": sum(r["boxes_without_grid_center"] for r in rows),
        "center_in_box_frames": sum(r["center_in_box"] for r in rows),
        "reference_union_fraction": sum(r["reference_union_pixels"] for r in rows)
        / (len(rows) * SIZE[0] * SIZE[1]),
        "models": models,
        "comparisons": {
            pair: {
                "different_masks": sum(r["mask_changes"][pair] > 0 for r in rows),
                "different_pixels": sum(r["mask_changes"][pair] for r in rows),
            }
            for pair in rows[0]["mask_changes"]
        },
    }


@torch.inference_mode()
def run(data, model_dir, kvasir):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    baseline = Path(__file__).with_name("held-out-predictions.json")
    manifest = data / "manifest.json"
    if file_digest(baseline) != TRAINING_REPORT or file_digest(manifest) != SAMPLE_SHA256:
        raise ValueError("Unexpected baseline or positive sample digest")
    old = json.loads(baseline.read_bytes())
    sample = json.loads(manifest.read_bytes())
    known = kvasir_hashes(kvasir, old["dataset"]["partition_ids"])
    models, fingerprints = {}, {}
    for name in METHODS:
        path = model_dir / f"{name}.safetensors"
        fingerprints[name] = state_digest(path)
        if fingerprints[name] != old["state_sha256"][name]:
            raise ValueError(f"Unexpected checkpoint for {name}")
        model = network().cpu().eval()
        model.load_state_dict(load_file(path), strict=True)
        models[name] = model
    rows, seen = [], set()
    for frame in sample["frames"]:
        path = data / frame["path"]
        if file_digest(path) != frame["sha256"]:
            raise ValueError(f"Unexpected image digest for {path.name}")
        with Image.open(path) as image:
            if list(image.size) != frame["source_size"]:
                raise ValueError(f"Image and annotation dimensions differ for {path.name}")
            pixels = resized_pixels(image)
        checksum = hashlib.sha256(pixels.tobytes()).digest()
        if checksum in known:
            raise ValueError(f"Input also seen in Kvasir-SEG: {path.name}")
        seen.add(checksum)
        x = torch.from_numpy(pixels).permute(2, 0, 1).contiguous().float() / 255
        rows.append(score_image(models, x.unsqueeze(0), frame))
    return {
        "dataset_doi": sample["doi"],
        "manifest_sha256": SAMPLE_SHA256,
        "training_report_sha256": TRAINING_REPORT,
        "model_state_sha256": fingerprints,
        "positive_procedures": sample["exams"],
        "torch_version": str(torch.__version__),
        "mask_threshold": "Single-channel logit strictly above zero.",
        "kvasir_overlap_at_input_resolution": 0,
        "distinct_resized_frames": len(seen),
        "by_procedure": {
            v: summarize([r for r in rows if r["video"] == v]) for v in sample["exams"]
        },
        "summary": summarize(rows),
        "per_frame": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample_directory", type=Path)
    parser.add_argument("model_directory", type=Path)
    parser.add_argument("kvasir_archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = run(args.sample_directory, args.model_directory, args.kvasir_archive)
    args.output.write_bytes((json.dumps(report, indent=2, allow_nan=False) + "\n").encode())


if __name__ == "__main__":
    main()
