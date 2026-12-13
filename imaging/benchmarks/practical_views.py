"""Export three cells3d planes and tile a Hubble observation for the offline labs.

See docs/practical-data/views/SOURCES.txt for the two independent data sources,
licences, checksums and instructions for recreating the local samples.
"""

import hashlib
import tempfile
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image

from workshop_ml import annotation_image, images

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "views"
TIFF_SHA256 = "afc7c7d80d38bfde09788b4064ac1e64ec14e88454ab785ebdc8dbba5ca3b222"
DEPTHS = (22, 34, 46)
THRESHOLD = 128
TILE = 704
TARGET = (608, 272, 832, 512)


def prepare_planes(source):
    """Extract the three original uint16 slices from the published ZCYX TIFF."""
    source = Path(source)
    if hashlib.sha256(source.read_bytes()).hexdigest() != TIFF_SHA256:
        raise ValueError("Expected the original scikit-image cells3d.tif")
    slices = []
    with Image.open(source) as image:
        for z in DEPTHS:
            image.seek(2 * z + 1)  # Channel 1 of two interleaved channels.
            slices.append(np.asarray(image))
    np.savez_compressed(DATA / "cells.npz", planes=slices)
    for plane, preview in enumerate(_exports()):
        preview.save(DATA / f"plane-{plane}.png")


def _exports():
    """Use one intensity window across depths before exporting the sampled stack."""
    with np.load(DATA / "cells.npz") as archive:
        raw = archive["planes"].astype(np.float64)
    scaled = (np.clip(raw, 3000, 21000) - 3000) * 255 / 18000
    # From ZYX to NIfTI XYZ. The affine represents array indices only.
    volume = nib.Nifti1Image(np.rint(scaled).astype(np.uint8).T, np.eye(4))
    previews = []
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "cells.nii"
        nib.save(volume, source)
        for plane in range(len(DEPTHS)):
            output = source.with_name(f"plane-{plane}.png")
            annotation_image.export(source, output, plane=plane)
            with Image.open(output) as image:
                previews.append(image.convert("L"))
    return previews


def planes():
    previews = _exports()
    runs = []
    for plane, (z, preview) in enumerate(zip(DEPTHS, previews, strict=True)):
        runs.append(
            {
                "plane": plane,
                "z": z,
                "file": f"views/plane-{plane}.png",
                "bright": int(np.count_nonzero(np.asarray(preview) >= THRESHOLD)),
            }
        )
    return {
        "width": previews[0].width,
        "height": previews[0].height,
        "threshold": THRESHOLD,
        "runs": runs,
    }


def tiles():
    """Test full containment in a single tile using half-open pixel bounds."""
    left, top, right, bottom = TARGET
    runs = []
    with images.open_image(DATA / "tiles.jpg") as source:
        for overlap in (0, 48, 96, 144, 192):
            boxes = [
                [x, y, x + width, y + height]
                for _, x, y, width, height in images.windows(source, TILE, overlap)
            ]
            covering = [
                i
                for i, (x1, y1, x2, y2) in enumerate(boxes)
                if x1 <= left and y1 <= top and x2 >= right and y2 >= bottom
            ]
            runs.append({"overlap": overlap, "boxes": boxes, "covering": covering})
    return {
        "file": "views/tiles.jpg",
        "width": source.width,
        "height": source.height,
        "size": TILE,
        "target": list(TARGET),
        "runs": runs,
    }


def build():
    return {"planes": planes(), "tiles": tiles()}
