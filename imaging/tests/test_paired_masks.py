import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image

from workshop_ml import paired_masks


class PairedMaskTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / "cases.json"
        self.cases = []

    def add(self, patient, mask, baseline, candidate):
        i = len(self.cases)
        case = {"patient": patient}
        for name, pixels in (
            ("image", [i + 1, 127]),
            ("mask", mask),
            ("baseline", baseline),
            ("candidate", candidate),
        ):
            case[name] = f"private-{i}-{name}.png"
            Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / case[name])
        self.cases.append(case)
        return case

    def report(self):
        self.path.write_text(json.dumps({"cases": self.cases}), encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            paired_masks.main([str(self.path)])
        self.assertNotIn("private", buf.getvalue())
        return json.loads(buf.getvalue())

    def test_equal_patient_weight_and_separate_negative_cases(self):
        hit, empty = [255, 0], [0, 0]
        self.add("private A", hit, hit, empty)
        self.add(" private A ", hit, hit, hit)
        self.add("private B", hit, empty, [1, 0])
        self.add("private A", empty, empty, hit)
        self.add("private A", empty, empty, empty)
        self.add("private C", empty, hit, empty)
        report = self.report()
        self.assertEqual((report["patients"], report["cases"]), (3, 6))
        pos = report["dice_on_positive_cases"]
        self.assertEqual((pos["patients"], pos["cases"]), (2, 3))
        self.assertEqual((pos["baseline"], pos["candidate"]), (0.5, 0.75))
        self.assertEqual(pos["candidate_minus_baseline"], 0.25)
        self.assertEqual(pos["difference_ci95"], [-0.5, 1.0])
        self.assertIsNone(pos["interval_unavailable"])
        neg = report["false_positive_fraction_on_negative_cases"]
        self.assertEqual((neg["patients"], neg["cases"]), (2, 3))
        self.assertEqual((neg["baseline"], neg["candidate"]), (0.5, 0.25))
        self.assertEqual(neg["candidate_minus_baseline"], -0.25)
        self.cases.reverse()
        self.assertEqual(self.report(), report)

    def test_no_invented_scores_or_intervals(self):
        self.add("private A", [0, 0], [0, 0], [0, 0])
        report = self.report()
        pos = report["dice_on_positive_cases"]
        self.assertEqual((pos["patients"], pos["cases"]), (0, 0))
        for key in ("baseline", "candidate", "candidate_minus_baseline", "difference_ci95"):
            self.assertIsNone(pos[key])
        neg = report["false_positive_fraction_on_negative_cases"]
        self.assertEqual(neg["candidate"], 0)
        self.assertEqual(neg["interval_unavailable"], "fewer_than_two_patients")
        self.add("private B", [0, 0], [0, 0], [0, 0])
        neg = self.report()["false_positive_fraction_on_negative_cases"]
        self.assertIsNone(neg["difference_ci95"])
        self.assertEqual(neg["interval_unavailable"], "constant_paired_difference")

    def test_identical_models_keep_pairing_even_when_each_model_varies(self):
        half = [1, 0]
        self.add("private A", half, half, half)
        self.add("private B", half, [0, 0], [0, 0])
        report = self.report()
        pos = report["dice_on_positive_cases"]
        self.assertEqual(pos["candidate_minus_baseline"], 0)
        self.assertIsNone(pos["difference_ci95"])
        self.assertEqual(pos["interval_unavailable"], "constant_paired_difference")
        self.assertIsNone(report["false_positive_fraction_on_negative_cases"]["candidate"])

    def test_reject_incomplete_pairs_duplicate_image_and_invalid_masks(self):
        row = self.add("private A", [1, 0], [1, 1], [1, 0])
        self.assertAlmostEqual(self.report()["dice_on_positive_cases"]["baseline"], 2 / 3)
        for override in ({"patient": " "}, {"candidate": None}, {"baseline": row["mask"]}):
            self.cases = [row | override]
            with self.subTest(override=override), self.assertRaises(ValueError):
                self.report()
        (self.root / "copy.png").write_bytes((self.root / row["image"]).read_bytes())
        self.cases = [row, row | {"image": "copy.png", "patient": "private B"}]
        with self.assertRaisesRegex(ValueError, "Repeated input"):
            self.report()
        self.cases = [row]
        for pixels in ([0], [0, 50], [1, 255]):
            Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / row["candidate"])
            with self.subTest(pixels=pixels), self.assertRaises(ValueError):
                self.report()

    def test_volume_is_one_case_and_mismatched_affine_is_rejected(self):
        volume = np.zeros((513, 2, 2), dtype=np.uint8)
        volume[0, 0, 0] = volume[512, 1, 1] = 1
        half = volume.copy()
        half[512, 1, 1] = 0
        row = {"patient": "private"}
        for name in ("image", "mask", "baseline", "candidate"):
            row[name] = name + ".nii"
            data = half if name == "baseline" else volume
            nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / row[name])
        self.cases.append(row)
        pos = self.report()["dice_on_positive_cases"]
        self.assertEqual(pos["cases"], 1)
        self.assertAlmostEqual(pos["baseline"], 2 / 3)
        self.assertEqual(pos["candidate"], 1)
        nib.save(nib.Nifti1Image(volume, np.diag([1, 2, 1, 1])), self.root / row["candidate"])
        with self.assertRaisesRegex(ValueError, "grid"):
            self.report()
