"""Public annotated geometric phantoms. Box coordinates are in pixels, right/bottom exclusive."""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent


def render(width, height, objects, seed):
    background = np.random.default_rng(seed).integers(12, 39, (height, width), dtype=np.uint8)
    image = Image.fromarray(background).convert("RGB")
    draw = ImageDraw.Draw(image)
    for label, x, y, r, b in objects:
        colour = (202, 91, 97) if label == 0 else (82, 194, 163)
        shape = draw.ellipse if label == 0 else draw.rectangle
        shape((x, y, r - 1, b - 1), fill=colour)
    return image


def public_cases(directory):
    data = json.loads((HERE / "fields.json").read_text())
    cases, truth = [], []
    for idx, (w, h, objects) in enumerate(data["cases"]):
        path = directory / f"{idx}.png"
        render(w, h, objects, 100_000 + idx).save(path)
        cases.append({"image": path})
        truth.append([objects])
    return cases, truth, data["classes"]
