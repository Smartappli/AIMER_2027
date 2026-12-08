"""Local occlusion sensitivity for a reviewed binary segmentation checkpoint."""

import argparse
import json
from pathlib import Path

import torch
from PIL import Image
from safetensors import safe_open
from safetensors.torch import load_file

from .quality_data import file_hash
from .training import Patches, network


@torch.inference_mode()
def occlusion(model, image, mask, grid=4):
    """Report signed changes in mean foreground probability inside the annotated ROI."""
    model.eval()
    roi = mask.bool()
    if not roi.any() or not 1 <= grid <= min(image.shape[-2:]):
        raise ValueError("Select a patch with foreground and a valid grid size")

    def probability(x):
        values = model(x.unsqueeze(0))[0].sigmoid()
        if values.shape != roi.shape or not torch.isfinite(values).all():
            raise ValueError("Invalid segmentation prediction")
        return values

    original = probability(image)
    score = original[roi].mean().item()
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
                    "probability_drop": score - probability(modified)[roi].mean().item(),
                }
            )
    return {
        "method": "mean-filled patch occlusion",
        "target": "mean foreground probability in annotated ROI",
        "probability": score,
        "size_wh": [width, height],
        "cells": cells,
    }, original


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
    output.mkdir(parents=True, exist_ok=True)
    (output / "explanation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
    )
    Image.fromarray((original[0] * 255).round().byte().numpy()).save(output / "probability.png")
    # A diverging map around white retains sign on an absolute probability scale.
    from PIL import ImageDraw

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
