"""Measure paired false alerts with three frozen Kvasir-SEG averages on negative REAL-Colon frames."""

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import torch
from held_out_predictions import ARCHIVE_SHA256, SIZE, file_digest, state_digest
from PIL import Image
from prediction_comparison import METHODS, evaluate_models
from real_colon_frames import VIDEOS
from workshop_ml.training import network

SAMPLE_SHA256 = "705a90ed3eb228e0548dd10d978a81a6c333f704fc6090883fbecab40131e17a"
TRAINING_REPORT = "7586962e09eaa742a1687abd1c0bb7325f18170e7bbba9039dfb9133274109ed"


def resized_pixels(image):
    return np.array(image.convert("RGB").resize(SIZE, Image.Resampling.BILINEAR))


def kvasir_hashes(archive, partitions):
    if file_digest(archive) != ARCHIVE_SHA256:
        raise ValueError("Unexpected Kvasir-SEG archive")
    hashes = set()
    with ZipFile(archive) as source:
        for ids in partitions.values():
            for uid in ids:
                with (
                    source.open(f"Kvasir-SEG/images/{uid}.jpg") as stream,
                    Image.open(stream) as im,
                ):
                    hashes.add(hashlib.sha256(resized_pixels(im).tobytes()).digest())
    if len(hashes) != 1000:
        raise ValueError("Expected 1,000 distinct resized Kvasir-SEG images")
    return hashes


def negative_images(directory, frames, training_hashes):
    # The pinned manifest is issued only after checking every XML in the four zero-lesion exams.
    for frame in frames:
        path = directory / frame["path"]
        if file_digest(path) != frame["sha256"]:
            raise ValueError(f"Image digest mismatch for {path.name}")
        with Image.open(path) as im:
            pixels = resized_pixels(im)
        if hashlib.sha256(pixels.tobytes()).digest() in training_hashes:
            raise ValueError(f"Input also present in Kvasir-SEG: {path.name}")
        x = torch.from_numpy(pixels).permute(2, 0, 1).contiguous().float() / 255
        yield path.stem, x, torch.zeros(pixels.shape[:2], dtype=torch.bool)


def summarize(rows):
    pixels = sum(row["pixels"] for row in rows)
    models, comparisons = {}, {}
    for method in METHODS:
        marked = [row["foreground_pixels"][method] for row in rows]
        alerts = sum(area > 0 for area in marked)
        models[method] = {
            "alert_frames": alerts,
            "false_alert_fraction": alerts / len(rows),
            "false_foreground_pixels": sum(marked),
            "false_foreground_fraction": sum(marked) / pixels,
        }
    for a, b in combinations(METHODS, 2):
        pair = f"{a}_to_{b}"
        alerts = [(r["foreground_pixels"][a] > 0, r["foreground_pixels"][b] > 0) for r in rows]
        differences = [r["comparisons"][pair] for r in rows]
        comparisons[pair] = {
            "both_alert": alerts.count((True, True)),
            "first_only": alerts.count((True, False)),
            "second_only": alerts.count((False, True)),
            "neither_alert": alerts.count((False, False)),
            "different_masks": sum(d["different_mask_pixels"] > 0 for d in differences),
            "different_mask_pixels": sum(d["different_mask_pixels"] for d in differences),
            "max_abs_probability_difference": max(
                d["max_abs_probability_difference"] for d in differences
            ),
        }
    return {"frames": len(rows), "pixels": pixels, "models": models, "comparisons": comparisons}


def run(data, model_dir, kvasir):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    baseline = Path(__file__).with_name("held-out-predictions.json")
    manifest = data / "manifest.json"
    if file_digest(baseline) != TRAINING_REPORT or file_digest(manifest) != SAMPLE_SHA256:
        raise ValueError("Training report or external sample differs from the frozen protocol")
    old = json.loads(baseline.read_bytes())
    sample = json.loads(manifest.read_bytes())
    paths = {m: model_dir / f"{m}.safetensors" for m in METHODS}
    states = {m: state_digest(p) for m, p in paths.items()}
    if any(v != old["state_sha256"][m] for m, v in states.items()):
        raise ValueError("Checkpoint state differs from the original held-out comparison")
    known = kvasir_hashes(kvasir, old["dataset"]["partition_ids"])
    scores = evaluate_models(network(), paths, negative_images(data, sample["frames"], known))
    rows = []
    for evidence, score in zip(sample["frames"], scores["per_image"], strict=True):
        if score["image_id"] != Path(evidence["path"]).stem or score["reference_pixels"]:
            raise ValueError("Unexpected image pairing or reference foreground")
        differences = {
            pair: {k: v for k, v in d.items() if k != "dice_difference"}
            for pair, d in score["comparisons"].items()
        }
        rows.append(
            {
                **evidence,
                "pixels": score["pixels"],
                "foreground_pixels": {
                    m: v["foreground_pixels"] for m, v in score["models"].items()
                },
                "comparisons": differences,
            }
        )
    return {
        "dataset_doi": sample["doi"],
        "negative_procedures": sample["exams"],
        "manifest_sha256": SAMPLE_SHA256,
        "training_report_sha256": TRAINING_REPORT,
        "model_state_sha256": states,
        "preprocessing": old["recipe"]["preprocessing"].split(";")[0],
        "device": "cpu",
        "torch_version": str(torch.__version__),
        "mask_threshold": scores["threshold"],
        "false_alert": "At least one predicted foreground pixel on a reference-negative frame.",
        "kvasir_overlap_at_input_resolution": 0,
        "by_procedure": {v: summarize([r for r in rows if r["video"] == v]) for v in VIDEOS},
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
