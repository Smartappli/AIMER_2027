import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image

from workshop_ml import adviser, input_profile, profile_summary


class InputProfileTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.manifest = self.root / "study.json"
        Image.new("L", (7, 5)).save(self.root / "private-case.png")

    def inspect(self, cases):
        self.manifest.write_text(json.dumps({"cases": cases}))
        buf = io.StringIO()
        with redirect_stdout(buf):
            input_profile.main([str(self.manifest)])
        self.assertNotIn("private", buf.getvalue())
        return profile_summary.decode(buf.getvalue().encode())

    def test_complete_partial_misaligned_and_mixed_input(self):
        case = {
            "image": "private-case.png",
            "mask": "private-case.png",
            "label": "private class",
            "planes": [[]],
        }
        report = self.inspect([case])
        for task in ("segmentation", "classification", "count"):
            self.assertEqual(profile_summary.assess(report, task)["data_status"], "ready")
        Image.new("L", (8, 4)).save(self.root / "mask.png")
        report = self.inspect([case, {"image": case["image"], "mask": "mask.png"}])
        self.assertEqual(profile_summary.assess(report, "segmentation")["data_status"], "mask_grid")
        self.assertEqual(profile_summary.assess(report, "count")["data_status"], "partial")
        report = self.inspect([{"image": case["image"]}])
        self.assertEqual(profile_summary.assess(report, "classification")["data_status"], "missing")
        nib.save(
            nib.Nifti1Image(np.zeros((7, 5, 3), dtype="uint8"), np.eye(4)), self.root / "volume.nii"
        )
        report = self.inspect([case, {"image": "volume.nii"}])
        self.assertEqual(report["dimensions"]["planes"], [1, 3])
        projection = profile_summary.assess(report, "segmentation")
        self.assertEqual(projection["data_status"], "mixed_format")
        self.assertNotIn("format", projection)
        advice = adviser.shortlist({"goal": "segmentation", "lang": "fr", **projection}, [])
        self.assertEqual(advice["status"], "needs_data_review")

    def test_rejects_malformed_annotations_and_extra_private_fields(self):
        case = {"image": "private-case.png"}
        for key, value in (
            ("planes", []),
            ("planes", [42]),
            ("planes", [[[1, 2]]]),
            ("planes", [[[0, 0, 0, 8, 1]]]),
            ("label", None),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.inspect([{**case, key: value}])
        valid = self.inspect([case])
        for change in (
            {"private": "identifier"},
            {"images": True},
            {"formats": {}},
            {"misaligned_masks": 2},
            {"dimensions": {"width": [8, 5]}},
            {"version": 2},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile_summary.decode(json.dumps({**valid, **change}))
        for raw in ('{"version":1,"version":1}', " " * 4097):
            with self.assertRaises(ValueError):
                profile_summary.decode(raw)
        with self.assertRaises(ValueError):
            self.inspect([])
