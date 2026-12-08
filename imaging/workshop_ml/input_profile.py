"""Inspect a local study manifest and emit aggregate input characteristics as JSON."""

import argparse
import json
import math
from pathlib import Path

from .descriptors import FORMATS
from .images import open_image
from .profile_summary import DIMENSIONS, LABELS


def local_file(root, name):
    if not isinstance(name, str) or not name:
        raise ValueError("Expected a local study file")
    file = (root / name).resolve(strict=True)
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("File outside the study directory")
    return file


def valid_boxes(planes, image):
    if not isinstance(planes, list) or len(planes) != image.planes:
        return False
    for boxes in planes:
        if not isinstance(boxes, list):
            return False
        for box in boxes:
            if not isinstance(box, list) or len(box) != 5:
                return False
            label, x, y, right, bottom = box
            if (
                type(label) is not int
                or label < 0
                or not all(type(v) in (float, int) and math.isfinite(v) for v in box[1:])
                or not (0 <= x < right <= image.width and 0 <= y < bottom <= image.height)
            ):
                return False
    return True


def inspect(manifest):
    root = manifest.parent.resolve()
    cases = json.loads(manifest.read_bytes())["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected at least one local image")
    formats = dict.fromkeys(sorted(FORMATS), 0)
    annotations = dict.fromkeys(LABELS, 0)
    dimensions = {}
    misaligned = 0
    for case in cases:
        with open_image(local_file(root, case["image"])) as image:
            formats[image.format] += 1
            for name in DIMENSIONS:
                size = int(getattr(image, name))
                lo, hi = dimensions.get(name, (size, size))
                dimensions[name] = [min(lo, size), max(hi, size)]
            if case.get("mask"):
                with open_image(local_file(root, case["mask"]), mask=True) as mask:
                    misaligned += int(not image.same_grid(mask))
                    annotations["masks"] += 1
            if "label" in case:
                label = case["label"]
                if type(label) is not int and not (isinstance(label, str) and label.strip()):
                    raise ValueError("Expected an image-level class label")
                annotations["image_labels"] += 1
            if "planes" in case:
                if not valid_boxes(case["planes"], image):
                    raise ValueError("Invalid reference boxes for the image grid")
                annotations["instances"] += 1
    return {
        "version": 1,
        "images": len(cases),
        "formats": formats,
        "annotations": annotations,
        "dimensions": dimensions,
        "misaligned_masks": misaligned,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(inspect(args.manifest), indent=2))


if __name__ == "__main__":
    main()
