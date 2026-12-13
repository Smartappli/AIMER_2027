"""Verify partition comparisons on synthetic clinical image files."""

import json
import tempfile
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage

from workshop_ml.input_profile import inspect, pixel_digest


class ClinicalFormatProfileTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.pixels = np.arange(-6, 6, dtype=np.int16).reshape(3, 4)

    def manifest(self, name, *cases):
        path = self.root / f"{name}.json"
        path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        return path

    def dicom(self, index, pixels, slope=2, intercept=-10, frames=1):
        path = self.root / f"slice-{index}.dcm"
        meta = FileMetaDataset()
        meta.TransferSyntaxUID = ExplicitVRLittleEndian
        meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
        meta.MediaStorageSOPInstanceUID = f"2.25.{index}"
        ds = FileDataset(str(path), {}, file_meta=meta, preamble=bytes(128))
        ds.SOPClassUID = meta.MediaStorageSOPClassUID
        ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
        ds.PatientID = f"synthetic-patient-{index}"
        ds.Rows, ds.Columns = pixels.shape
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.BitsStored = ds.BitsAllocated = 16
        ds.HighBit = 15
        ds.PixelRepresentation = 1
        ds.RescaleSlope = slope
        ds.RescaleIntercept = intercept
        ds.NumberOfFrames = frames
        ds.PixelData = pixels.astype("<i2").tobytes() * frames
        ds.save_as(path, enforce_file_format=True)
        return path

    def test_dicom_digest_uses_rescaled_measurements_and_ignores_identifiers(self):
        source = self.dicom(1, self.pixels)
        renamed = self.dicom(2, self.pixels)
        equivalent = self.dicom(3, self.pixels * 2, slope=1)
        shifted = self.dicom(4, self.pixels, intercept=-9)
        self.assertNotEqual(source.read_bytes(), renamed.read_bytes())
        digest = pixel_digest(source)
        self.assertEqual(digest, pixel_digest(renamed))
        self.assertEqual(digest, pixel_digest(equivalent))
        self.assertNotEqual(digest, pixel_digest(shifted))

    def test_dicom_and_nifti_match_across_formats_before_and_after_a_turn(self):
        source = self.dicom(1, self.pixels)
        # NIfTI stores the x axis first. The DICOM array starts with rows.
        image = nib.Nifti1Image(self.pixels.T[:, :, None], np.eye(4))
        image.header.set_slope_inter(2, -10)
        nib.save(image, self.root / "slice.nii.gz")
        turned = self.dicom(2, np.rot90(self.pixels))
        train = self.manifest("train", {"image": source.name})
        validation = self.manifest("validation", {"image": "slice.nii.gz"})
        test = self.manifest("test", {"image": turned.name})
        local = self.root / "pixels.json"
        profile = inspect(
            train,
            validation_manifest=validation,
            test_manifest=test,
            compare_files=True,
            pixel_report=local,
            compare_orientations=True,
        )
        self.assertFalse(any(profile["file_overlaps"].values()))
        self.assertNotIn("synthetic-patient", json.dumps(profile))
        self.assertNotIn("pixel_overlaps", profile)
        report = json.loads(local.read_text())
        self.assertEqual(
            report["pixel_overlaps"], {"train_validation": 1, "train_test": 0, "validation_test": 0}
        )
        self.assertEqual(
            report["orientation_overlaps"],
            {"train_validation": 1, "train_test": 1, "validation_test": 1},
        )
        self.assertNotIn("synthetic-patient", local.read_text())

    def test_one_changed_measurement_breaks_a_rotated_dicom_match(self):
        train = self.manifest("train", {"image": self.dicom(1, self.pixels).name})
        changed = np.rot90(self.pixels).copy()
        changed[-1, -1] += 1
        test = self.manifest("test", {"image": self.dicom(2, changed).name})
        local = self.root / "pixels.json"
        inspect(train, test_manifest=test, pixel_report=local, compare_orientations=True)
        self.assertEqual(json.loads(local.read_text())["orientation_overlaps"], {"train_test": 0})

    def test_equal_volumes_can_have_misaligned_mask_grids(self):
        voxels = np.stack([self.pixels, -self.pixels], axis=2)
        image = self.root / "image.nii"
        aligned = self.root / "aligned.nii.gz"
        moved = self.root / "moved.nii.gz"
        nib.save(nib.Nifti1Image(voxels, np.eye(4)), image)
        nib.save(nib.Nifti1Image(voxels, np.eye(4)), aligned)
        affine = np.eye(4)
        affine[2, 3] = 5
        nib.save(nib.Nifti1Image(voxels, affine), moved)
        self.assertEqual(pixel_digest(image), pixel_digest(moved))
        train = self.manifest(
            "train",
            {"image": image.name, "mask": aligned.name},
            {"image": image.name, "mask": moved.name},
        )
        profile = inspect(train)
        self.assertEqual(
            profile["dimensions"], {"width": [3, 3], "height": [4, 4], "planes": [2, 2]}
        )
        self.assertEqual(profile["annotations"]["masks"], 2)
        self.assertEqual(profile["misaligned_masks"], 1)

    def test_unsupported_held_out_dimensions_leave_no_pixel_report(self):
        train = self.manifest("train", {"image": self.dicom(1, self.pixels).name})
        multi = self.dicom(2, self.pixels, frames=2)
        series = self.root / "series.nii.gz"
        nib.save(nib.Nifti1Image(np.zeros((3, 4, 2, 2)), np.eye(4)), series)
        for path, error in ((multi, "single-frame DICOM"), (series, "3D NIfTI")):
            with self.subTest(path=path.name):
                test = self.manifest("test", {"image": path.name})
                local = self.root / "report.json"
                with self.assertRaisesRegex(ValueError, error):
                    inspect(train, test_manifest=test, pixel_report=local)
                self.assertFalse(local.exists())
