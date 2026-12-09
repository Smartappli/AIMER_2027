"""Fine-tune shared tensors with annotations mounted on the current hospital's worker."""

import hashlib
import json
import os
import re
from pathlib import Path

import torch
import yaml
from safetensors import safe_open
from safetensors.torch import load_file, save_file
from torch.utils.data import DataLoader

from . import quality_data


def dataset_directory(name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", name):
        raise ValueError("Invalid local dataset name")
    root = Path(os.environ["SITE_DATASETS_DIR"]).resolve(strict=True)
    directory = (root / name).resolve(strict=True)
    if not directory.is_relative_to(root) or not directory.is_dir():
        raise ValueError("Dataset must be inside the site directory")
    return directory


def restore(model, path, expected):
    with safe_open(path, framework="pt", device="cpu") as source:
        metadata = source.metadata() or {}
    if any(metadata.get(key) != value for key, value in expected.items()):
        raise ValueError("Checkpoint does not match the model architecture, task or class order")
    model.load_state_dict(load_file(str(path)), strict=True)


def detector_identity(yolo):
    names = [yolo.names[i] for i in range(len(yolo.names))]
    architecture = {k: v for k, v in yolo.model.yaml.items() if k != "yaml_file"}
    return {
        "task": f"ultralytics-{yolo.task}",
        "classes": json.dumps(names, ensure_ascii=False),
        "architecture": hashlib.sha256(
            json.dumps(architecture, sort_keys=True).encode()
        ).hexdigest(),
    }


def train_counter(directory, parent, destination, epochs, progress, tracking, *, device="cpu"):
    from ultralytics.cfg import get_cfg
    from ultralytics.data.dataset import YOLODataset

    from .counting import counter

    yolo = counter(os.environ.get("COUNT_WEIGHTS"))
    model = yolo.model.to(device).float().train()
    config = get_cfg()
    model.args = config
    names = [yolo.names[i] for i in range(len(yolo.names))]
    metadata = detector_identity(yolo)
    if parent is not None:
        restore(model, parent, metadata)
    spec = yaml.safe_load((directory / "data.yaml").read_text(encoding="utf-8"))
    labels = spec["names"]
    if isinstance(labels, dict):
        labels = [labels[i] for i in range(len(labels))]
    train_dir = (directory / spec["train"]).resolve(strict=True)
    if labels != names or not train_dir.is_relative_to(directory) or not train_dir.is_dir():
        raise ValueError("A local image directory and matching class order are required")
    size = int(os.getenv("COUNT_TRAIN_SIZE", "640"))
    data = YOLODataset(
        img_path=str(train_dir),
        imgsz=size,
        batch_size=2,
        augment=False,
        hyp=config,
        data={"names": yolo.names, "nc": len(names), "channels": 3},
        task=yolo.task,
    )
    if not any(len(item["cls"]) for item in data.labels):
        raise ValueError("The training split needs annotated instances")
    loader = DataLoader(data, batch_size=2, shuffle=True, collate_fn=data.collate_fn)
    for key, value in model.named_parameters():
        value.requires_grad_(".dfl." not in key)
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=0.0003)
    total = epochs * len(loader)
    progress(0, total)
    for epoch in range(epochs):
        loss_sum = 0.0
        for step, batch in enumerate(loader, start=1):
            batch = {
                key: value.to(device) if isinstance(value, torch.Tensor) else value
                for key, value in batch.items()
            }
            batch["img"] = batch["img"].float().div_(255)
            optimizer.zero_grad(set_to_none=True)
            loss = model.loss(batch)[0].sum()
            if not torch.isfinite(loss):
                raise ValueError("Non-finite detector training loss")
            loss.backward()
            optimizer.step()
            loss_sum += loss.detach().item()
            progress(epoch * len(loader) + step, total)
        if tracking:
            tracking.metric("detector_training_loss", loss_sum / len(loader), epoch + 1)
    save_file(
        {
            key: value.detach().cpu().contiguous().clone()
            for key, value in model.state_dict().items()
        },
        str(destination),
        metadata={
            **metadata,
            "training_examples": str(len(data)),
            **quality_data.metadata(quality_data.detector_inventory(data, len(names))),
        },
    )
