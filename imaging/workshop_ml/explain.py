"""Local occlusion sensitivity for segmentation regions and whole-image classes."""

import argparse
import json
from pathlib import Path

import torch
from PIL import Image, ImageDraw
from safetensors import safe_open
from safetensors.torch import load_file

from .quality_data import file_hash
from .training import Patches, network


def occluded_cells(image, grid, score, original):
    if not 1 <= grid <= min(image.shape[-2:]):
        raise ValueError("Select a valid occlusion grid size")
    mean = image.mean(dim=(-2, -1), keepdim=True)
    height, width = image.shape[-2:]
    cells = []
    for row in range(grid):
        for col in range(grid):
            x0, x1 = width * col // grid, width * (col + 1) // grid
            y0, y1 = height * row // grid, height * (row + 1) // grid
            modified = image.clone()
            modified[:, y0:y1, x0:x1] = mean
            cells.append(
                {
                    "box_xyxy": [x0, y0, x1, y1],
                    "probability_drop": original - score(modified),
                }
            )
    return cells


@torch.inference_mode()
def occlusion(model, image, mask, grid=4):
    """Report signed changes in mean foreground probability inside the annotated ROI."""
    model.eval()
    roi = mask.bool()
    if not roi.any():
        raise ValueError("Select a patch with foreground")

    def probability(x):
        values = model(x.unsqueeze(0))[0].sigmoid()
        if values.shape != roi.shape or not torch.isfinite(values).all():
            raise ValueError("Invalid segmentation prediction")
        return values

    original = probability(image)
    score = original[roi].mean().item()
    return {
        "method": "mean-filled patch occlusion",
        "target": "mean foreground probability in annotated ROI",
        "probability": score,
        "size_wh": [image.shape[-1], image.shape[-2]],
        "cells": occluded_cells(image, grid, lambda x: probability(x)[roi].mean().item(), score),
    }, original


@torch.inference_mode()
def class_occlusion(model, image, classes, grid=4):
    """Keep the original predicted class fixed while occluding each input region."""
    model.eval()

    def probabilities(x):
        logits = model(x.unsqueeze(0))
        if logits.shape != (1, len(classes)) or not torch.isfinite(logits).all():
            raise ValueError("Invalid classification prediction")
        return logits[0].softmax(0)

    original = probabilities(image)
    index = original.argmax().item()
    score = original[index].item()
    return {
        "method": "mean-filled patch occlusion",
        "target": classes[index],
        "probability": score,
        "class_probabilities": dict(zip(classes, original.tolist(), strict=True)),
        "size_wh": [image.shape[-1], image.shape[-2]],
        "cells": occluded_cells(image, grid, lambda x: probabilities(x)[index].item(), score),
    }


def explain(checkpoint, image, mask, patch, output):
    with safe_open(checkpoint, framework="pt") as f:
        meta = f.metadata() or {}
    if meta.get("task") != "binary-segmentation":
        raise ValueError("A binary segmentation checkpoint is required")
    model = network(meta["encoder"], meta["decoder"])
    model.load_state_dict(load_file(str(checkpoint)))
    data = Patches([{"image": image, "mask": mask}])
    if not 0 <= patch < len(data):
        raise ValueError("Patch index outside the image")
    tensor, target = data[patch]
    report, original = occlusion(model, tensor, target)
    report.update(checkpoint_sha256=file_hash(checkpoint), window=list(data.items[patch][1]))
    write_explanation(output, report)
    Image.fromarray((original[0] * 255).round().byte().numpy()).save(output / "probability.png")


def write_explanation(output, report):
    output.mkdir(parents=True, exist_ok=True)
    (output / "explanation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
    )
    # A diverging map around white retains sign on an absolute probability scale.
    visual = Image.new("RGB", tuple(report["size_wh"]), "white")
    draw = ImageDraw.Draw(visual)
    for cell in report["cells"]:
        x0, y0, x1, y1 = cell["box_xyxy"]
        delta = cell["probability_drop"]
        shade = 255 - round(min(1, abs(delta)) * 255)
        draw.rectangle(
            (x0, y0, x1 - 1, y1 - 1),
            fill=(255, shade, shade) if delta >= 0 else (shade, shade, 255),
        )
    visual.save(output / "occlusion.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkpoint", "image", "mask", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--patch", type=int, default=0)
    args = parser.parse_args()
    explain(args.checkpoint, args.image, args.mask, args.patch, args.output)


if __name__ == "__main__":
    main()
