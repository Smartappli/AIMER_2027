"""Exercise image decoding, geometry, occlusion and pair integrity offline."""

import tempfile
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid

from benchmarks.practical_sources import DATA
from workshop_ml import images, quality_data
from workshop_ml.mask_metrics import overlap_counts
from workshop_ml.patch_occlusion import patch_scores


def pixels(name):
    with Image.open(DATA / f"{name}.png") as image:
        return np.array(image)


def polarity():
    """Use a synthetic DICOM container without patient metadata or actual clinical tags."""
    original = pixels("hrf")
    meta = FileMetaDataset()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    runs = {}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "sample.dcm"
        ds = FileDataset(path, {}, file_meta=meta, preamble=bytes(128))
        ds.Rows, ds.Columns = original.shape
        ds.SamplesPerPixel = 1
        ds.BitsStored = ds.BitsAllocated = 8
        ds.HighBit = 7
        ds.PixelRepresentation = 0
        ds.RescaleSlope = 1
        ds.PixelData = (255 - original).tobytes()
        for mode in ("MONOCHROME2", "MONOCHROME1"):
            ds.PhotometricInterpretation = mode
            for offset in (0, -255):
                ds.RescaleIntercept = offset
                ds.save_as(path, enforce_file_format=True)
                with images.open_image(path) as source:
                    decoded = source.region(0, 0, 0, source.width, source.height)
                runs[f"{mode}/{offset}"] = {
                    "min": int(decoded.min()),
                    "max": int(decoded.max()),
                    "mae": round(float(np.abs(decoded - original.astype(float)).mean()), 4),
                }
    return {"runs": runs}


def save_volume(path, stack, spacing, origin):
    affine = np.diag([spacing, 1.24, 1.25, 1])
    affine[0, 3] = origin
    volume = nib.Nifti1Image(stack.T, affine)
    volume.header.set_xyzt_units("micron")
    nib.save(volume, path)


def geometry():
    """Hold the sampled array fixed while changing its declared world coordinates."""
    stack = np.stack([pixels(f"kidney-{z}") for z in (6, 7, 8)])
    runs = {}
    with tempfile.TemporaryDirectory() as tmp:
        scan, segmentation = Path(tmp) / "scan.nii", Path(tmp) / "mask.nii"
        save_volume(scan, stack, 1.24, 0)
        with images.open_image(scan) as image:
            for spacing in (1.24, 2.48):
                for origin in (0, 24.8):
                    save_volume(segmentation, (stack >= 128).astype("uint8"), spacing, origin)
                    with images.open_image(segmentation, mask=True) as mask:
                        match = image.same_grid(mask)
                        runs[f"{spacing}/{origin}"] = {
                            "aligned": bool(match),
                            "area": overlap_counts(image, mask)[0] if match else None,
                            "last_x": round(
                                float(mask.affine[0, 0] * (mask.width - 1) + mask.affine[0, 3]), 2
                            ),
                        }
    return {"shape": list(stack.shape[::-1]), "runs": runs}


def occlusion():
    """The score is mean RGB intensity, not a model prediction."""
    image = pixels("cat").transpose(2, 0, 1) / 255.0
    runs = {}
    for baseline, fill in (("zero", 0), ("mean", image.mean(axis=(1, 2), keepdims=True))):
        cells = patch_scores(image, 3, np.mean, image.mean(), fill=fill, clone=np.copy)
        runs[baseline] = [round(float(c["probability_drop"]), 6) for c in cells]
    return {
        "score": round(float(image.mean()), 6),
        "mean_rgb": np.rint(image.mean(axis=(1, 2)) * 255).astype(int).tolist(),
        "runs": runs,
    }


def inventory():
    """The masks are teaching thresholds, not anatomical labels."""
    pairs = [("a", "a"), ("b", "b")]
    runs = {}
    for key, order in (("A", pairs), ("B", pairs[::-1]), ("C", [("a", "b"), ("b", "a")])):
        files = []
        for image, mask in order:
            area = pixels(f"mask-{mask}").sum()
            files.append((DATA / f"field-{image}.png", DATA / f"mask-{mask}.png", [area]))
        runs[key] = {
            "pairs": [list(pair) for pair in order],
            **quality_data.inventory(files, 1, len(files)),
        }
    return {"runs": runs}
