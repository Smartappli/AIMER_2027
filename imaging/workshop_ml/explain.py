"""Local occlusion sensitivity for segmentation regions and whole-image classes."""

import argparse
import hashlib
import json
from pathlib import Path

import torch
from PIL import Image, ImageDraw
from safetensors import safe_open
from safetensors.torch import load_file

from .quality_data import file_hash
from .training import Patches, network


def occlusion_protocol(image, grid, baseline):
    if image.ndim != 3 or min(image.shape) < 1 or not image.is_floating_point():
        raise ValueError("Expected a channel-first floating-point image")
    if not torch.isfinite(image).all():
        raise ValueError("Expected finite input pixels")
    if type(grid) is not int or not 1 <= grid <= min(image.shape[-2:]):
        raise ValueError("Select a valid occlusion grid size")
    if baseline == "mean":
        fill = image.mean(dim=(-2, -1), keepdim=True)
    elif baseline == "zero":
        fill = image.new_zeros((image.shape[0], 1, 1))
    else:
        raise ValueError("Select a mean or zero occlusion baseline")
    return fill, {
        "method": f"{baseline}-filled patch occlusion",
        "grid": grid,
        "baseline": baseline,
        "fill_values": fill.flatten().tolist(),
        "box_convention": "xyxy_half_open",
        "cell_coordinate_space": "model_input_pixels",
        "probability_drop_definition": "original_minus_occluded",
        "size_wh": [image.shape[-1], image.shape[-2]],
    }


def occluded_cells(image, grid, score, original, *, fill=None):
    if fill is None:
        fill, _ = occlusion_protocol(image, grid, "mean")
    height, width = image.shape[-2:]
    cells = []
    for row in range(grid):
        for col in range(grid):
            x0, x1 = width * col // grid, width * (col + 1) // grid
            y0, y1 = height * row // grid, height * (row + 1) // grid
            modified = image.clone()
            modified[:, y0:y1, x0:x1] = fill
            cells.append(
                {
                    "box_xyxy": [x0, y0, x1, y1],
                    "probability_drop": original - score(modified),
                }
            )
    return cells


@torch.inference_mode()
def occlusion(model, image, mask, grid=4, *, baseline="mean"):
    """Report signed changes in mean foreground probability inside the annotated ROI."""
    model.eval()
    fill, protocol = occlusion_protocol(image, grid, baseline)
    if mask.shape != (1, *image.shape[-2:]) or not torch.isfinite(mask).all():
        raise ValueError("Expected a finite foreground mask aligned with the input")
    roi = mask.bool()
    if not roi.any():
        raise ValueError("Select a patch with foreground")

    def probability(x):
        logits = model(x.unsqueeze(0))
        if logits.shape != (1, *roi.shape) or not torch.isfinite(logits).all():
            raise ValueError("Invalid segmentation prediction")
        return logits[0].sigmoid()

    original = probability(image)
    score = original[roi].mean().item()
    return {
        **protocol,
        "target": "mean foreground probability in annotated ROI",
        "probability": score,
        "cells": occluded_cells(
            image, grid, lambda x: probability(x)[roi].mean().item(), score, fill=fill
        ),
    }, original


@torch.inference_mode()
def class_occlusion(model, image, classes, grid=4, *, baseline="mean"):
    """Keep the original predicted class fixed while occluding each input region."""
    model.eval()
    fill, protocol = occlusion_protocol(image, grid, baseline)

    def probabilities(x):
        logits = model(x.unsqueeze(0))
        if logits.shape != (1, len(classes)) or not torch.isfinite(logits).all():
            raise ValueError("Invalid classification prediction")
        return logits[0].softmax(0)

    original = probabilities(image)
    index = original.argmax().item()
    score = original[index].item()
    return {
        **protocol,
        "target": classes[index],
        "probability": score,
        "class_probabilities": dict(zip(classes, original.tolist(), strict=True)),
        "cells": occluded_cells(
            image, grid, lambda x: probabilities(x)[index].item(), score, fill=fill
        ),
    }


def tensor_digest(tensor):
    """Hash dtype:shape and a newline followed by contiguous little-endian C-order bytes."""
    array = tensor.detach().cpu().contiguous().numpy()
    array = array.astype(array.dtype.newbyteorder("<"), copy=False)
    dimensions = ",".join(str(n) for n in array.shape)
    digest = hashlib.sha256(f"{array.dtype.str}:{dimensions}\n".encode("ascii"))
    digest.update(array.tobytes(order="C"))
    return array.dtype.str, digest.digest()


def tensor_fingerprint(tensor):
    dtype, digest = tensor_digest(tensor)
    return {"sha256": digest.hex(), "dtype": dtype, "shape_chw": list(tensor.shape)}


def explain(checkpoint, image, mask, patch, output, *, grid=4, baseline="mean"):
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
    report, original = occlusion(model, tensor, target, grid=grid, baseline=baseline)
    window = data.items[patch][1]
    roi = target.bool().byte()
    report.update(
        checkpoint_sha256=file_hash(checkpoint),
        window=list(window),
        source_window=dict(zip(("plane", "x", "y", "width", "height"), window, strict=True)),
        input_tensor=tensor_fingerprint(tensor),
        roi={**tensor_fingerprint(roi), "foreground_pixels": int(roi.sum())},
    )
    write_explanation(output, report)
    Image.fromarray((roi[0] * 255).numpy()).save(output / "roi.png")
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
    parser.add_argument("--grid", type=int, default=4, help="Number of rows and columns")
    parser.add_argument("--baseline", choices=("mean", "zero"), default="mean")
    args = parser.parse_args()
    explain(
        args.checkpoint,
        args.image,
        args.mask,
        args.patch,
        args.output,
        grid=args.grid,
        baseline=args.baseline,
    )


if __name__ == "__main__":
    main()
