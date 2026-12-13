"""Reproduce the geometry and the two scripted readings on the original CC0 samples."""

import hashlib
import unittest

from PIL import Image

from benchmarks import practical_review


class PracticalReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        examples = practical_review.build()
        cls.boxes = examples["boxes"]
        cls.agreement = examples["agreement"]

    def test_samples_match_the_scikit_image_registry(self):
        for sample, digest in (
            (self.boxes, "cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7"),
            (self.agreement, "c7fb60789fe394c485f842291ea3b21e50d140f39d6dcb5fb9917cc178225455"),
        ):
            with self.subTest(image=sample["image"]):
                path = practical_review.DATA / sample["image"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
                with Image.open(path) as image:
                    self.assertEqual(image.size, (sample["width"], sample["height"]))

    def test_one_box_can_meet_both_one_or_neither_iou_threshold(self):
        self.assertEqual(self.boxes["reference"], [172, 18, 412, 310])
        runs = self.boxes["runs"]
        for offset, run in zip(range(0, 101, 10), runs, strict=True):
            with self.subTest(offset=offset):
                self.assertEqual(run["offset"], offset)
                self.assertEqual(run["box"], [172 + offset, 18, 412 + offset, 310])
                self.assertEqual(run["count"], 1)
                self.assertAlmostEqual(run["iou"], (240 - offset) / (240 + offset))
                self.assertIs(run["match50"], offset <= 80)
                self.assertIs(run["match75"], offset <= 30)
        self.assertEqual(runs[8]["iou"], 0.5)

    def test_tile_order_and_readings_against_black_pixel_counts(self):
        sample = self.agreement
        self.assertEqual((sample["columns"], sample["rows"]), (4, 4))
        with Image.open(practical_review.DATA / sample["image"]) as image:
            counts = [
                image.crop((x, y, x + 100, y + 82)).convert("L").histogram()[0]
                for y in range(0, 328, 82)
                for x in range(0, 400, 100)
            ]
        self.assertEqual(sample["coverage"], [n / 8200 for n in counts])
        self.assertEqual(sample["a"], [n >= 1640 for n in counts])
        for run in sample["runs"]:
            self.assertEqual(run["b"], [n >= 82 * run["threshold"] for n in counts])

    def test_same_observed_agreement_can_hide_different_margins(self):
        runs = {run["threshold"]: run for run in self.agreement["runs"]}
        self.assertEqual(set(runs), {10, 15, 20, 30, 60})
        for threshold, counts in {
            10: (7, 0, 4, 5),
            15: (7, 0, 3, 6),
            20: (7, 0, 0, 9),
            30: (6, 1, 0, 9),
            60: (3, 4, 0, 9),
        }.items():
            with self.subTest(threshold=threshold):
                run = runs[threshold]
                keys = ("both", "aOnly", "bOnly", "neither")
                self.assertEqual(tuple(run[key] for key in keys), counts)
                both, _, _, neither = counts
                p_a, p_b = sum(self.agreement["a"]) / 16, sum(run["b"]) / 16
                observed = (both + neither) / 16
                expected = p_a * p_b + (1 - p_a) * (1 - p_b)
                self.assertEqual(run["observed"], observed)
                self.assertAlmostEqual(run["positive"], 2 * both / (16 * (p_a + p_b)))
                self.assertAlmostEqual(run["negative"], 2 * neither / (16 * (2 - p_a - p_b)))
                self.assertAlmostEqual(run["kappa"], (observed - expected) / (1 - expected))
        self.assertEqual(runs[10]["observed"], runs[60]["observed"])
        self.assertGreater(runs[10]["kappa"], runs[60]["kappa"])
        self.assertTrue(self.agreement["a"][9])
        self.assertFalse(runs[30]["b"][9])
