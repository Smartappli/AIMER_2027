"""Repeat the six-model comparison at a fixed training budget and three specified seeds."""

import argparse
import json
import os
from pathlib import Path
from statistics import fmean
from tempfile import TemporaryDirectory
from time import perf_counter

import torch
from external_false_alerts import SAMPLE_SHA256, TRAINING_REPORT, kvasir_hashes, negative_images
from held_out_predictions import (
    ARCHIVE_SHA256,
    SPLIT_SHA256,
    file_digest,
    fit_candidates,
    partitions,
    read_examples,
    state_digest,
)
from prediction_comparison import aggregate_models, paired_image
from safetensors.torch import load_file
from workshop_ml.training import network

SITES = ("A", "B", "C")
METHODS = (*SITES, "raw", "capped", "bgv")
PARENT_SEEDS = (41, 42, 43)


def deterministic_cpu():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)


def fit_round(root, groups, examples, seed):
    local = root / "local"
    local.mkdir()
    seeds = dict(zip(("parent", *SITES), range(seed, seed + 4), strict=True))
    start = perf_counter()
    model, contributions = fit_candidates(
        root, groups, examples, seeds=seeds, local_directory=local
    )
    trained = perf_counter()
    means = aggregate_models(
        root / "averages",
        model,
        contributions["parent"],
        [contributions[i] for i in SITES],
        [len(groups[i]) for i in SITES],
    )
    paths = {i: local / f"{i}.safetensors" for i in SITES} | means
    timing = {
        "training": trained - start,
        "three_averages_and_verification": perf_counter() - trained,
    }
    return contributions, paths, timing


def score(models, identifier, image, target):
    row = paired_image(models, identifier, image, target)
    return {
        "id": identifier,
        "reference": row["reference_pixels"],
        "foreground": [row["models"][k]["foreground_pixels"] for k in METHODS],
        "intersection": [row["models"][k]["intersection_pixels"] for k in METHODS],
        "raw_vs_capped_mask_pixels": row["comparisons"]["raw_to_capped"]["different_mask_pixels"],
        "capped_vs_bgv_mask_pixels": row["comparisons"]["capped_to_bgv"]["different_mask_pixels"],
    }


def dice(row, method_index):
    truth = row["reference"]
    if truth == 0:
        raise ValueError(
            "The fixed Kvasir-SEG evaluation set contains only positive reference masks"
        )
    return 2 * row["intersection"][method_index] / (truth + row["foreground"][method_index])


@torch.inference_mode()
def evaluate(paths, examples, groups, rome, archive):
    models = {}
    for method, path in paths.items():
        model = network().cpu().eval()
        model.load_state_dict(load_file(path), strict=True)
        models[method] = model
    internal = [score(models, uid, *examples[uid]) for uid in groups["evaluation"]]
    manifest = rome / "manifest.json"
    if file_digest(manifest) != SAMPLE_SHA256:
        raise ValueError("Unexpected Rome evaluation manifest")
    frames = json.loads(manifest.read_bytes())["frames"]
    known = kvasir_hashes(archive, groups)
    external = []
    for frame, (uid, image, mask) in zip(frames, negative_images(rome, frames, known), strict=True):
        row = score(models, uid, image, mask)
        if row.pop("reference") or any(row.pop("intersection")):
            raise ValueError("Expected a negative external reference")
        row["video"] = frame["video"]
        external.append(row)
    return internal, external


def summaries(internal, external):
    dice_scores = {}
    alerts = {}
    for j, method in enumerate(METHODS):
        vals = [dice(row, j) for row in internal]
        dice_scores[method] = fmean(vals)
        per_exam = {}
        for row in external:
            group = per_exam.setdefault(row["video"], [])
            group.append(row["foreground"][j] > 0)
        if sorted(map(len, per_exam.values())) != [30, 30, 30, 30]:
            raise ValueError("The protocol requires the four designated 30-frame examinations")
        counts = {video: sum(a) for video, a in per_exam.items()}
        omit_one_rates = [(sum(counts.values()) - n) / 90 for n in counts.values()]
        alerts[method] = {
            "alert_frames": sum(counts.values()),
            "alert_frames_by_exam": counts,
            "leave_one_exam_out_fraction_range": [min(omit_one_rates), max(omit_one_rates)],
        }
    comparisons = {}
    for source in SITES:
        a = METHODS.index(source)
        for dest in ("raw", "capped", "bgv"):
            b = METHODS.index(dest)
            diff = [dice(row, b) - dice(row, a) for row in internal]
            comparisons[f"{source}_to_{dest}"] = {
                "mean_paired_dice_difference": fmean(diff),
                "improved": sum(v > 0 for v in diff),
                "worsened": sum(v < 0 for v in diff),
                "tied": diff.count(0),
            }
    return {
        "kvasir_mean_image_dice": dice_scores,
        "kvasir_local_to_federated": comparisons,
        "rome_false_alerts": alerts,
    }


def report(seed, contributions, paths, timing, groups, examples, rome, archive):
    base = Path(__file__).with_name("held-out-predictions.json")
    if file_digest(base) != TRAINING_REPORT:
        raise ValueError("The original training report must match the published reference")
    baseline = json.loads(base.read_bytes())
    seeds = dict(zip(("parent", *SITES), range(seed, seed + 4), strict=True))
    shared_hashes = {k: state_digest(p) for k, p in contributions.items()}
    model_hashes = {k: state_digest(p) for k, p in paths.items()}
    if seed == 41:
        restored = shared_hashes | {m: model_hashes[m] for m in ("raw", "capped", "bgv")}
        if restored != baseline["state_sha256"]:
            raise ValueError("The seed-41 training did not reproduce the original seven states")
    internal, external = evaluate(paths, examples, groups, rome, archive)
    summary = summaries(internal, external)
    if seed == 41:
        for i, method in enumerate(METHODS):
            if method in SITES:
                continue
            for row, old in zip(internal, baseline["per_image"], strict=True):
                if (
                    row["id"] != old["image_id"]
                    or row["foreground"][i] != old["models"][method]["foreground_pixels"]
                    or row["intersection"][i] != old["models"][method]["intersection_pixels"]
                ):
                    raise ValueError("The seed-41 predictions differ from the original experiment")
    return {
        "seeds": seeds,
        "training_implementation": baseline["implementation_reference"],
        "kvasir_archive_sha256": ARCHIVE_SHA256,
        "split_sha256": SPLIT_SHA256,
        "partition_reference_report_sha256": TRAINING_REPORT,
        "rome_manifest_sha256": SAMPLE_SHA256,
        "helper_sha256": file_digest(Path(os.environ["AIMER_FHE_BIN"])),
        "torch_version": str(torch.__version__),
        "checkpoint_sha256": {
            "parent_and_exported_sites": shared_hashes,
            "evaluated_models": model_hashes,
        },
        "training_images": {name: len(groups[name]) for name in seeds},
        "epochs": {"parent": 2, "A": 1, "B": 1, "C": 1},
        "batch_size": 2,
        "elapsed_seconds": timing,
        "model_order_in_frame_arrays": METHODS,
        "summary": summary,
        "kvasir_frames": internal,
        "rome_frames": external,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("split_directory", type=Path)
    parser.add_argument("rome_directory", type=Path)
    parser.add_argument("seed", type=int, choices=PARENT_SEEDS)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    deterministic_cpu()
    groups = partitions(args.archive, args.split_directory)
    examples = read_examples(args.archive, groups)
    with TemporaryDirectory() as work:
        contributions, paths, timing = fit_round(Path(work), groups, examples, args.seed)
        result = report(
            args.seed,
            contributions,
            paths,
            timing,
            groups,
            examples,
            args.rome_directory,
            args.archive,
        )
    args.output.write_bytes((json.dumps(result, indent=1, allow_nan=False) + "\n").encode())


if __name__ == "__main__":
    main()
