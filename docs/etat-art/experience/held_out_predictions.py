"""Fit three simulated Kvasir-SEG sites and compare clear and BGV aggregates on held-out images."""

import argparse
import hashlib
import json
import os
import platform
import shutil
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import torch
from PIL import Image
from prediction_comparison import aggregate_models, evaluate_models
from safetensors.torch import load_file
from torch.utils.data import TensorDataset
from workshop_ml.averaging import capped_weights
from workshop_ml.training import network, save_model_state, train

ARCHIVE_SHA256 = "03b30e21d584e04facf49397a2576738fd626815771afbbf788f74a7153478f7"
SPLIT_COMMIT = "d594c08b7f3a1cc40ef878284b5fc29de822bf18"
SPLIT_SHA256 = {
    "train": "49992c7c6c80abf02032050d4ae754236da3ba1041f609659ad0043ff6d1795c",
    "val": "d9b48bd3d980324edb39df97764fdbb5489b2583f088fb49c659b76f6d20876b",
}
SIZE = (96, 96)
SEEDS = {"parent": 41, "A": 42, "B": 43, "C": 44}


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def partitions(archive, directory):
    if file_digest(archive) != ARCHIVE_SHA256:
        raise ValueError("Unexpected Kvasir-SEG archive digest")
    split = {}
    for key, digest in SPLIT_SHA256.items():
        path = directory / f"{key}.txt"
        if file_digest(path) != digest:
            raise ValueError(f"Unexpected digest for {key}.txt")
        split[key] = path.read_text(encoding="utf-8").splitlines()
    ids, evaluation = split["train"], split["val"]
    if len(ids) != 880 or len(evaluation) != 120 or len(set(ids + evaluation)) != 1000:
        raise ValueError("Expected 880 unique training and 120 disjoint validation IDs")
    ids = sorted(ids, key=lambda uid: hashlib.sha256(f"aimer-v1/{uid}".encode()).digest())
    return {
        "parent": ids[:128],
        "A": ids[352:],
        "B": ids[128:288],
        "C": ids[288:352],
        "evaluation": evaluation,
    }


def read_examples(archive, groups):
    examples = {}
    seen = set()
    with ZipFile(archive) as source:
        for ids in groups.values():
            for uid in ids:
                with (
                    source.open(f"Kvasir-SEG/images/{uid}.jpg") as rgb_file,
                    source.open(f"Kvasir-SEG/masks/{uid}.jpg") as mask_file,
                    Image.open(rgb_file) as image,
                    Image.open(mask_file) as mask,
                ):
                    if image.size != mask.size:
                        raise ValueError(f"Image and mask dimensions differ for {uid}")
                    pixels = np.array(image.convert("RGB").resize(SIZE, Image.Resampling.BILINEAR))
                    target = np.array(mask.convert("L").resize(SIZE, Image.Resampling.NEAREST))
                digest = hashlib.sha256(pixels.tobytes()).digest()
                if digest in seen:
                    raise ValueError(f"Duplicate resized image at {uid}")
                seen.add(digest)
                rgb = torch.from_numpy(pixels).permute(2, 0, 1).contiguous().float() / 255
                examples[uid] = (rgb, torch.from_numpy(target >= 128))
    return examples


def state_digest(path):
    """Hash sorted tensor names, dtypes, shapes and contiguous CPU bytes independent of metadata."""
    digest = hashlib.sha256()
    state = load_file(path)
    for name in sorted(state):
        array = state[name].numpy()
        header = json.dumps([name, array.dtype.str, array.shape], separators=(",", ":"))
        digest.update(header.encode() + b"\n")
        digest.update(array.tobytes(order="C"))
    return digest.hexdigest()


def fit_candidates(root, groups, examples, *, seeds=SEEDS, local_directory=None):
    torch.manual_seed(seeds["parent"])
    model = network()
    paths = {}
    for group in seeds:
        ids = groups[group]
        images, targets = zip(*(examples[uid] for uid in ids), strict=True)
        dataset = TensorDataset(torch.stack(images), torch.stack(targets).unsqueeze(1).float())
        if group != "parent":
            model.load_state_dict(load_file(paths["parent"]), strict=True)
            torch.manual_seed(seeds[group])
        print(f"Fitting {group} on {len(ids)} images", flush=True)
        train(model, dataset, 2 if group == "parent" else 1, lambda *_: None)
        state = model.state_dict()
        if group != "parent":
            if local_directory is not None:
                # Local inference uses the site's trained normalization buffers.
                save_model_state(
                    state, local_directory / f"{group}.safetensors", "resnet18", "unet", len(ids)
                )
            # The protected workshop round transfers trainable tensors with frozen parent buffers.
            state = load_file(paths["parent"])
            state.update(dict(model.named_parameters()))
        path = root / f"{group}.safetensors"
        save_model_state(state, path, "resnet18", "unet", len(ids))
        paths[group] = path
    return model, paths


def run(archive, split_directory, root):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    helper = Path(os.environ["AIMER_FHE_BIN"])
    helper_digest = file_digest(helper)
    groups = partitions(archive, split_directory)
    examples = read_examples(archive, groups)
    model, checkpoints = fit_candidates(root, groups, examples)
    sites = ("A", "B", "C")
    paths = [checkpoints[site] for site in sites]
    samples = [len(groups[site]) for site in sites]
    print("Aggregating frozen checkpoints", flush=True)
    means = aggregate_models(root / "aggregates", model, checkpoints["parent"], paths, samples)
    print("Scoring held-out images", flush=True)
    scores = evaluate_models(model, means, ((uid, *examples[uid]) for uid in groups["evaluation"]))
    return {
        "implementation_reference": "12c704563a03712754183a9a54dea7406f51ac91",
        "dataset": {
            "source": "https://datasets.simula.no/downloads/kvasir-seg.zip",
            "archive_sha256": ARCHIVE_SHA256,
            "split_commit": SPLIT_COMMIT,
            "split_sha256": SPLIT_SHA256,
            "partition_ids": groups,
        },
        "recipe": {
            "network": "SMP Unet / timm resnet18, no pretrained weights",
            "preprocessing": "96x96 bilinear RGB / 255; nearest grayscale mask >= 128",
            "seeds": SEEDS,
            "epochs": {"parent": 2, "A": 1, "B": 1, "C": 1},
            "samples": samples,
            "effective_weights": capped_weights(samples),
            "number_of_parameters": sum(value.numel() for value in model.parameters()),
        },
        "runtime": {
            "python": platform.python_version(),
            "architecture": platform.machine(),
            "device": "cpu",
            "threads": torch.get_num_threads(),
            **{
                pkg: version(pkg)
                for pkg in (
                    "torch",
                    "numpy",
                    "Pillow",
                    "segmentation-models-pytorch",
                    "timm",
                    "flwr",
                    "safetensors",
                )
            },
            "helper_sha256": helper_digest,
        },
        "state_sha256": {name: state_digest(path) for name, path in (checkpoints | means).items()},
        **scores,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("split_directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--save-aggregates", type=Path, help="Keep the three fitted averages in a new directory"
    )
    args = parser.parse_args()
    if args.save_aggregates is not None and args.save_aggregates.exists():
        parser.error("--save-aggregates requires a new directory")
    with TemporaryDirectory() as folder:
        report = run(args.archive, args.split_directory, Path(folder))
        if args.save_aggregates is not None:
            # Publish the directory only after all three validated checkpoints have been copied.
            with TemporaryDirectory(dir=args.save_aggregates.parent) as stage:
                saved = Path(stage) / "averages"
                shutil.copytree(Path(folder) / "aggregates", saved)
                saved.rename(args.save_aggregates)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
