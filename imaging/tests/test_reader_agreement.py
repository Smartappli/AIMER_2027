import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image

from workshop_ml import reader_agreement as agreement


class ReaderAgreementTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.root / "readings.json"
        self.cases = []
        self.study = {
            "readers": {"a": "private reader 1", "b": "private reader 2"},
            "independent": True,
            "cases": self.cases,
        }

    def add(self, patient, a, b):
        row = {"patient": "private " + str(patient)}
        self.cases.append(row)
        for key, pixels in (("image", [len(self.cases), 42]), ("a", a), ("b", b)):
            if pixels is None:
                row[key] = None
                continue
            row[key] = f"private-{len(self.cases)}-{key}.png"
            Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / row[key])
        return row

    def report(self, *args):
        self.path.write_text(json.dumps(self.study), encoding="utf-8")
        with redirect_stdout(io.StringIO()) as out:
            agreement.main([str(self.path), *args])
        self.assertNotIn("private", out.getvalue())
        self.assertNotIn(str(self.root), out.getvalue())
        return json.loads(out.getvalue())

    def test_presence_is_symmetric_and_overlap_gives_each_patient_equal_weight(self):
        left, right, empty = [255, 0], [0, 1], [0, 0]
        self.add(1, left, right)
        self.add(1, left, left)
        self.add(2, right, right)
        for p in (2, 3):
            self.add(p, left, empty)
        self.add(4, empty, left)
        for p in (1, 2, 3, 4):
            self.add(p, empty, empty)
        report = self.report()
        self.assertNotIn("by_case", report)
        presence = report["presence_by_case"]
        self.assertEqual((presence["cases"], presence["patients"]), (10, 4))
        self.assertEqual(
            presence["counts"], {"both_positive": 3, "a_only": 2, "b_only": 1, "both_negative": 4}
        )
        self.assertEqual(presence["observed"]["value"], 0.7)
        self.assertEqual(presence["positive"]["value"], 2 / 3)
        self.assertEqual(presence["negative"]["value"], 8 / 11)
        self.assertEqual(presence["cohen_kappa"]["value"], 0.4)
        self.assertIsNotNone(presence["cohen_kappa"]["ci95"])
        spatial = report["dice_both_positive_by_patient"]
        self.assertEqual(
            (spatial["cases"], spatial["patients"], spatial["disjoint_cases"]), (3, 2, 1)
        )
        self.assertEqual(spatial["value"], 0.75)
        self.assertEqual(spatial["ci95"], [0.5, 1])
        self.cases.reverse()
        self.assertEqual(self.report(), report)
        for row in self.cases:
            row["a"], row["b"] = row["b"], row["a"]
        presence["counts"].update(a_only=1, b_only=2)
        self.assertEqual(self.report(), report)

    def test_missing_is_neither_a_negative_reading_nor_a_zero_dice(self):
        empty, hit = [0, 0], [1, 0]
        self.add(1, None, hit)
        self.add(2, empty, None)
        self.add(3, None, None)
        report = self.report()
        self.assertEqual(report["presence_by_case"]["cases"], 0)
        self.assertIsNone(report["presence_by_case"]["observed"]["value"])
        self.assertIsNone(report["dice_both_positive_by_patient"]["value"])
        self.add(4, empty, empty)
        self.add(4, hit, empty)
        self.add(4, hit, [0, 255])
        report = self.report("--by-case")
        self.assertEqual((report["planned_cases"], report["planned_patients"]), (6, 4))
        self.assertEqual(report["excluded"], {"missing_a": 1, "missing_b": 1, "missing_both": 1})
        presence = report["presence_by_case"]
        self.assertEqual((presence["cases"], presence["patients"]), (3, 1))
        self.assertEqual(presence["observed"]["interval_unavailable"], "fewer_than_two_patients")
        self.assertEqual([r["row"] for r in report["by_case"]], list(range(1, 7)))
        self.assertEqual([r["dice_both_positive"] for r in report["by_case"]], [None] * 5 + [0])
        self.assertEqual(report["dice_both_positive_by_patient"]["value"], 0)

    def test_uniform_margins_and_undefined_bootstrap_replicates(self):
        hit, empty = [1, 0], [0, 0]
        self.add(1, hit, hit)
        self.add(2, hit, hit)
        report = self.report()
        presence = report["presence_by_case"]
        self.assertEqual(presence["positive"]["value"], 1)
        self.assertIsNone(presence["negative"]["value"])
        self.assertIsNone(presence["cohen_kappa"]["value"])
        self.assertEqual(
            report["dice_both_positive_by_patient"]["interval_unavailable"], "constant_resamples"
        )
        self.add(3, empty, empty)
        kappa = self.report()["presence_by_case"]["cohen_kappa"]
        self.assertEqual(kappa["value"], 1)
        self.assertIsNone(kappa["ci95"])
        self.assertEqual(kappa["interval_unavailable"], "undefined_resample")
        self.assertEqual(agreement.presence_scores(0, 1, 1, 0)["cohen_kappa"], -1)

    def test_resampling_keeps_repeated_cases_together(self):
        # The patients have different numbers of cases but both agree half the time.
        for patient, repeats in ((1, 1), (2, 3)):
            for _ in range(repeats):
                self.add(patient, [1, 0], [0, 0])
                self.add(patient, [0, 0], [0, 0])
        observed = self.report()["presence_by_case"]["observed"]
        self.assertEqual(
            observed, {"value": 0.5, "ci95": None, "interval_unavailable": "constant_resamples"}
        )

    def test_refuse_ambiguous_studies_and_reused_or_invalid_files(self):
        row = self.add(1, [1, 0], [1, 0])
        original = self.study.copy()
        for change in (
            {"readers": {"a": "X", "b": " x "}},
            {"independent": 1},
            {"readers": {}},
            {"independent": False},
        ):
            self.study = original | change
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.report()
        self.study = original
        for change in ({"patient": " "}, {"a": row["b"]}, {"b": row["image"]}, {"b": ""}):
            self.study["cases"] = [row | change]
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.report()
        self.study["cases"] = [{"patient": "A", "image": row["image"], "a": None}]
        with self.assertRaisesRegex(ValueError, "Both readings"):
            self.report()
        (self.root / "copy.png").write_bytes((self.root / row["image"]).read_bytes())
        self.study["cases"] = [row, row | {"image": "copy.png", "patient": "another"}]
        with self.assertRaisesRegex(ValueError, "Repeated input"):
            self.report()
        self.study["cases"] = [row]
        for pixels in ([0], [0, 12], [1, 255]):
            Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / row["a"])
            with self.subTest(pixels=pixels), self.assertRaises(ValueError):
                self.report()

    def test_one_bit_and_eight_bit_files_can_agree_exactly(self):
        row = self.add(1, [1, 0], [255, 0])
        one_bit = Image.new("1", (2, 1))
        one_bit.putpixel((0, 0), 1)
        one_bit.save(self.root / row["a"])
        self.assertEqual(self.report()["dice_both_positive_by_patient"]["value"], 1)

    def test_grid_check_and_dice_across_tiles_and_slices(self):
        data = np.zeros((513, 2, 2), dtype=np.uint8)
        row = {"patient": "P", "image": "image.nii", "a": "a.nii", "b": "b.nii"}
        self.cases.append(row)
        for key, pixel in (("image", (1, 0, 0)), ("a", (0, 0, 0)), ("b", (512, 1, 1))):
            data[pixel] = 1
            nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / row[key])
        self.assertEqual(self.report()["dice_both_positive_by_patient"]["value"], 4 / 5)
        nib.save(nib.Nifti1Image(data, np.diag([1, 2, 1, 1])), self.root / row["b"])
        with self.assertRaisesRegex(ValueError, "grid"):
            self.report()
