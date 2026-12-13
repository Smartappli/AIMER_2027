"""Read local cases as aligned two-dimensional fields at native resolution."""

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import nibabel as nib
import numpy as np
import openslide
import pydicom
from PIL import Image
from pydicom.pixels import apply_modality_lut


@dataclass
class Source:
    width: int
    height: int
    planes: int
    region: object
    affine: object = None
    format: str = "2d"
    # DICOM slices remain 2D in the catalogue. Their decoded scale can differ
    # from that of a raster image with the same data type and channel count.
    is_dicom: bool = False

    def same_grid(self, other):
        return (
            (self.width, self.height, self.planes) == (other.width, other.height, other.planes)
            and (self.affine is None) == (other.affine is None)
            and (self.affine is None or np.allclose(self.affine, other.affine))
        )


@contextmanager
def open_image(path, mask=False):
    path = Path(path)
    name = path.name.lower()
    if name.endswith((".nii", ".nii.gz")):
        img = nib.load(path)
        if len(img.shape) != 3:
            raise ValueError("Expected one 3D NIfTI volume")

        def read(z, x, y, w, h):
            return np.asarray(img.dataobj[x : x + w, y : y + h, z]).T

        yield Source(*img.shape, read, img.affine, "volume")
    elif name.endswith((".svs", ".tif", ".tiff")) and openslide.OpenSlide.detect_format(path):
        with openslide.OpenSlide(path) as slide:

            def tile(z, x, y, w, h):
                return np.asarray(slide.read_region((x, y), 0, (w, h)).convert("RGB"))

            yield Source(*slide.dimensions, 1, tile, format="slide")
    elif name.endswith(".dcm"):
        ds = pydicom.dcmread(path)
        if int(ds.get("NumberOfFrames", 1)) != 1:
            raise ValueError("Supply single-frame DICOM slices")
        # Bound decoded pixel storage before invoking a transfer-syntax decoder.
        height, width, samples, bits = (
            int(ds.get(field, 0))
            for field in ("Rows", "Columns", "SamplesPerPixel", "BitsAllocated")
        )
        if (
            min(height, width) < 1
            or samples not in (1, 3, 4)
            or bits not in (1, 8, 16, 32, 64)
            or height * width * samples * max(1, bits // 8) > 128 * 1024**2
        ):
            raise ValueError("Unsupported DICOM dimensions or pixel size")
        arr = ds.pixel_array
        if not mask and ds.PhotometricInterpretation in ("MONOCHROME1", "MONOCHROME2"):
            arr = apply_modality_lut(arr, ds)
            if ds.PhotometricInterpretation == "MONOCHROME1":
                arr = -arr.astype(np.float32)
        yield Source(
            arr.shape[1],
            arr.shape[0],
            1,
            lambda z, x, y, w, h: arr[y : y + h, x : x + w],
            is_dicom=True,
        )
    else:
        with Image.open(path) as img:
            if img.width * img.height > 64_000_000 or getattr(img, "n_frames", 1) != 1:
                raise ValueError("Large slides require a tiled OpenSlide-compatible file")

            def crop(z, x, y, w, h):
                area = img.crop((x, y, x + w, y + h))
                if area.mode == "LA":
                    area = area.getchannel("L")
                elif area.mode in ("RGBA", "CMYK") or (area.mode == "P" and not mask):
                    area = area.convert("RGB")
                return np.asarray(area)

            yield Source(*img.size, 1, crop)


def windows(source, tile=512, overlap=0):
    if not 0 <= overlap < tile:
        raise ValueError("Invalid tile overlap")

    def starts(length):
        positions = [0]
        while positions[-1] + tile < length:
            positions.append(positions[-1] + tile - overlap)
        return positions

    for z in range(source.planes):
        for y in starts(source.height):
            for x in starts(source.width):
                yield z, x, y, min(tile, source.width - x), min(tile, source.height - y)


def rgb(array):
    image = np.asarray(array)
    if image.ndim == 2:
        image = np.repeat(image[:, :, None], 3, axis=2)
    if image.ndim != 3 or image.shape[-1] != 3 or not np.isfinite(image).all():
        raise ValueError("Expected finite grayscale or RGB pixels")
    if image.dtype == np.uint8:
        return np.ascontiguousarray(image)
    lo, hi = np.percentile(image, (1, 99))
    if hi <= lo:
        lo, hi = float(image.min()), float(image.max())
    return np.clip((image.astype(np.float32) - lo) * 255 / max(hi - lo, 1e-8), 0, 255).astype(
        np.uint8
    )


def binary_mask(array):
    if array.ndim == 3:
        if not np.all(array == array[:, :, :1]):
            raise ValueError("Use a single-channel binary mask")
        array = array[:, :, 0]
    if array.ndim != 2 or not np.isfinite(array).all():
        raise ValueError("Invalid mask")
    return (array > 0).astype(np.uint8)
