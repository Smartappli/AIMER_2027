import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from workshop_ml import image_drift, site_performance
from workshop_ml.images import open_image


class SitePerformanceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.image = self.enterContext(open_image(self.png("image", [10, 20, 30])))

    def png(self, name, pixels):
        path = self.root / f"{name}.png"
        Image.fromarray(np.array([pixels], dtype=np.uint8)).save(path)
        return path

    def measure(self, mask, prediction):
        case = {
            "image": "image.png",
            "mask": self.png("mask", mask).name,
            "prediction": self.png("prediction", prediction).name,
        }
        return site_performance.measure(self.root, case, self.image)

    def test_equivalent_directory_spelling_keeps_the_file_boundary(self):
        study = self.root / "study"
        (study / "nested").mkdir(parents=True)
        alias = study / "nested" / ".."
        case = {
            "image": self.png("study/image", [10, 20, 30]).name,
            "mask": self.png("study/mask", [1, 0, 0]).name,
            "prediction": self.png("study/prediction", [1, 0, 0]).name,
        }
        self.assertEqual(site_performance.measure(alias, case, self.image), (1, 0, None))
        self.png("outside", [1, 0, 0])
        for field in ("image", "mask", "prediction"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "outside"):
                site_performance.measure(alias, {**case, field: "../outside.png"}, self.image)

    def test_partial_empty_and_disjoint_predictions(self):
        positive, negative = [255, 255, 0], [0, 0, 0]
        self.assertEqual(self.measure(positive, [1, 0, 0]), (2 / 3, 0, None))
        self.assertEqual(self.measure(positive, negative), (0, 1, None))
        self.assertEqual(self.measure(positive, [0, 0, 1]), (0, 1, None))
        self.assertEqual(self.measure(negative, negative), (None, None, 0))
        self.assertEqual(self.measure(negative, positive), (None, None, 1))

    def test_each_patient_has_equal_weight_within_each_reference_class(self):
        hit, miss = (1, 0, None), (0, 1, None)
        false_alarm, clear = (None, None, 1), (None, None, 0)
        before = [
            ("a", hit),
            ("a", miss),
            ("b", hit),
            ("a", false_alarm),
            ("a", clear),
            ("c", clear),
        ]
        after = [("d", miss), ("d", false_alarm)]
        report = site_performance.summarize(before, after)
        for metric, old, new in (
            ("dice_on_positive_cases", 0.75, 0),
            ("no_overlap_fraction_on_positive_cases", 0.25, 1),
            ("false_positive_fraction_on_negative_cases", 0.25, 1),
        ):
            with self.subTest(metric=metric):
                self.assertEqual(
                    report[metric],
                    {
                        "reference": {"patients": 2, "cases": 3, "mean": old},
                        "current": {"patients": 1, "cases": 1, "mean": new},
                        "change": new - old,
                    },
                )

    def test_dice_limit_accounts_for_rounding_in_both_patient_means(self):
        before = [("a", (27 / 40, 0, None)), ("b", (16 / 40, 0, None))]
        after = [("c", (23 / 40, 0, None)), ("d", (16 / 40, 0, None))]
        report = site_performance.summarize(before, after)
        for limit, expected in ((0.05, []), (0.049999999999, ["dice_on_positive_cases"])):
            with self.subTest(limit=limit):
                findings = image_drift._performance_findings(report, {"max_dice_drop": limit})
                self.assertEqual(list(findings), expected)

    def test_zero_dice_limit_remains_strict_for_the_smallest_representable_drop(self):
        before = [("a", (1.0, 0, None))]
        after = [("b", (float(np.nextafter(1.0, 0.0)), 0, None))]
        report = site_performance.summarize(before, after)
        findings = image_drift._performance_findings(report, {"max_dice_drop": 0})
        self.assertEqual(list(findings), ["dice_on_positive_cases"])

    def test_absent_class_produces_no_mean_or_change(self):
        before, after = [("a", (0, 1, None))], [("b", (None, None, 0))]
        report = site_performance.summarize(before, after)
        empty = {"patients": 0, "cases": 0, "mean": None}
        self.assertEqual(report["dice_on_positive_cases"]["current"], empty)
        self.assertEqual(report["no_overlap_fraction_on_positive_cases"]["current"], empty)
        self.assertEqual(report["false_positive_fraction_on_negative_cases"]["reference"], empty)
        for metric in report.values():
            self.assertIsNone(metric["change"])

    def test_rejects_nonbinary_masks_and_mismatched_grids_on_either_side(self):
        valid = [1, 0, 0]
        for invalid in ([0, 2, 1], [1, 0, 255], [0, 1]):
            for mask, prediction in ((invalid, valid), (valid, invalid)):
                with self.subTest(mask=mask, prediction=prediction), self.assertRaises(ValueError):
                    self.measure(mask, prediction)

    def test_cannot_use_reference_file_as_prediction(self):
        name = self.png("mask", [1, 0, 0]).name
        case = {"image": "image.png", "mask": name, "prediction": f"./{name}"}
        with self.assertRaises(ValueError):
            site_performance.measure(self.root, case, self.image)
