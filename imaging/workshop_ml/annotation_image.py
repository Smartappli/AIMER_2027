"""Export an aligned 2D preview for the browser annotation editor on a hospital workstation."""

import argparse
from pathlib import Path

from PIL import Image

from .images import open_image, rgb


def export(source, output, plane=0):
    with open_image(source) as image:
        if not 0 <= plane < image.planes or max(image.width, image.height) > 4096:
            raise ValueError("Choose an existing plane up to 4096 pixels per side")
        pixels = rgb(image.region(plane, 0, 0, image.width, image.height))
        with output.open("xb") as stream:
            Image.fromarray(pixels).save(stream, format="PNG")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plane", type=int, default=0, help="Zero-based plane for volumes")
    args = parser.parse_args()
    export(args.source, args.output, args.plane)
