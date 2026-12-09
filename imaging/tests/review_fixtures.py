"""Independently enrolled synthetic references for transport, smoke and integration tests."""

import json
import os
import shutil
from pathlib import Path

from PIL import Image, ImageDraw
from safetensors.torch import save_file

from workshop_ml.quality_data import file_hash, inventory, segmentation_inventory

SITES = ("alpha", "beta", "gamma")


def pin_fixture(path):
    Path(str(path) + ".sha256").write_text(file_hash(path), encoding="ascii")


def policy(root, site, profile, seed, snapshot, images, name):
    from benchmarks.fixtures import render

    folder = Path(root) / "review" / site / "v1" / profile
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(seed, folder / "seed")
    index = SITES.index(site)
    labels = [[0, 16, 16, 32, 32], [1, 38, 34, 54, 50]]
    render(64, 64, labels, 82021 + index).save(folder / "holdout.png")
    group = {
        "patient": "held-out",
        "device": "instrument",
        "image": "holdout.png",
        "image_sha256": file_hash(folder / "holdout.png"),
    }
    if profile == "count":
        group["planes"] = [labels]
    else:
        mask = Image.new("L", (64, 64))
        ImageDraw.Draw(mask).rectangle([16, 16, 32, 32], fill=255)
        mask.save(folder / "mask.png")
        group.update(mask="mask.png", mask_sha256=file_hash(folder / "mask.png"))
    dataset = {
        **snapshot,
        "previous_class_counts": snapshot["class_counts"],
        "version": "fixture-v1",
        "reviewers": ["reader-a", "reader-b"],
        "patients": ["training"],
        "image_hashes": [file_hash(i) for i in images],
    }
    config = {
        "baseline": "seed",
        "baseline_sha256": file_hash(seed),
        "datasets": {name: dataset},
        "holdout": [group],
        "limits": {
            "class_shift": 0.1,
            "relative_update": 2.0,
            "dice": 1.0,
            "recall": 1.0,
            "mae": 4,
        },
        "count_options": {"tile": 64, "overlap_px": 16, "confidence": 0.25, "iou": 0.5},
    }
    if profile == "count":
        config["poisoning_profiles"] = {
            "v2": {"recall": 0.5, "mae": 2.0},
            "v3": {
                "recall": {"two_sites": 2 / 3, "three_sites": 1 / 3},
                "mae": {"two_sites": 8 / 3, "three_sites": 4 / 3},
            },
        }
    (folder / "policy.json").write_text(json.dumps(config), encoding="utf-8")
    return folder


def segmentation_policies(root, model):
    from workshop_ml.federation import dataset_at_site
    from workshop_ml.training import save_model

    seed = root / "baseline.safetensors"
    save_model(model, seed, "resnet18", "unet")
    os.environ["FLOWER_BASELINE"] = str(seed)
    for site in SITES:
        cases = dataset_at_site(root / site)
        images = {c["image"] for c, _ in cases.items}
        policy(
            root, site, "unet-resnet18", seed, segmentation_inventory(cases), images, "federation"
        )
    return seed


def counting_policies(root):
    from workshop_ml.counting import counter
    from workshop_ml.site_training import detector_identity

    yolo = counter(os.environ["COUNT_WEIGHTS"])
    seed = root / "count.safetensors"
    save_file(
        {k: v.clone() for k, v in yolo.model.float().state_dict().items()},
        str(seed),
        metadata=detector_identity(yolo),
    )
    for site in SITES:
        data = root / site / "fields"
        images = sorted((data / "images/train").glob("*.png"))
        pairs = []
        for image in images:
            label = data / "labels/train" / (image.stem + ".txt")
            counts = [0, 0]
            for line in label.read_text().splitlines():
                counts[int(line.split()[0])] += 1
            pairs.append((image, label, counts))
        policy(root, site, "count", seed, inventory(pairs, 2, len(images)), images, "fields")
