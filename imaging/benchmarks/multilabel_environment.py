"""Identify the loaded OpenCV build and verify CPU runtime dependencies."""

import base64
import hashlib
import json
from importlib.metadata import distribution
from pathlib import Path

import cv2
import numpy as np
import torch
import torchvision

from .vision_multilabel import versions


def inspect_runtime():
    packages = versions()
    result = torchvision.ops.nms(torch.zeros((1, 4)), torch.ones(1), 0.5)
    if result.tolist() != [0]:
        raise RuntimeError("TorchVision CPU operator failed")
    if cv2.cvtColor(np.zeros((2, 2, 3), dtype=np.uint8), cv2.COLOR_RGB2GRAY).shape != (2, 2):
        raise RuntimeError("OpenCV CPU operation failed")
    owners = {}
    actual = None
    for name in ("opencv-python", "opencv-python-headless"):
        dist = distribution(name)
        packages[name] = dist.version
        for item in dist.files or []:
            if (
                item.parent.as_posix() != "cv2"
                or not item.name.startswith("cv2.")
                or item.suffix not in {".so", ".pyd"}
            ):
                continue
            if item.hash is None or item.hash.mode != "sha256":
                continue
            binary = Path(dist.locate_file(item))
            if binary.is_file():
                if actual is None:
                    with binary.open("rb") as stream:
                        actual = hashlib.file_digest(stream, "sha256").digest()
                owners[name] = item.hash.value
    if not actual:
        raise RuntimeError("OpenCV binary not found in package manifests")
    token = base64.urlsafe_b64encode(actual).decode().rstrip("=")
    matched = [name for name, digest in owners.items() if digest == token]
    if not matched:
        raise RuntimeError("OpenCV binary does not match an installed wheel")
    return {
        "packages": packages,
        "torchvision_nms": "ok",
        "opencv_cvtColor": "ok",
        "opencv_shared_path": len(owners) > 1,
        "opencv_binary_sha256": actual.hex(),
        "opencv_matching_distributions": matched,
        "opencv_gui": next(
            line.split(":", 1)[1].strip()
            for line in cv2.getBuildInformation().splitlines()
            if "GUI:" in line
        ),
    }


if __name__ == "__main__":
    print(json.dumps(inspect_runtime(), indent=2))
