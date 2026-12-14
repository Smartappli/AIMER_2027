"""Check the numerical answers independently of the generated browser report."""

import unittest

import numpy as np

from benchmarks import practical_imaging as labs


class ImageLabTests(unittest.TestCase):
    def test_only_one_combination_recovers_the_original(self):
        runs = labs.polarity()["runs"]
        self.assertEqual(len(runs), 4)
        self.assertEqual([key for key, r in runs.items() if not r["mae"]], ["MONOCHROME1/-255"])
        self.assertEqual(runs["MONOCHROME1/0"]["mae"], 255)
        self.assertEqual(runs["MONOCHROME2/0"]["min"], 126)
        self.assertEqual(runs["MONOCHROME2/-255"]["max"], -38)

    def test_equal_shapes_do_not_permit_mismatched_grids(self):
        report = labs.geometry()
        self.assertEqual(report["shape"], [160, 160, 3])
        self.assertEqual(report["runs"]["1.24/0"]["area"], 8695)
        for key in ("1.24/24.8", "2.48/0", "2.48/24.8"):
            row = report["runs"][key]
            self.assertFalse(row["aligned"])
            self.assertIsNone(row["area"])
            self.assertGreater(row["last_x"], 197.16)

    def test_equal_area_occlusions_partition_the_image(self):
        report = labs.occlusion()
        zero, mean = report["runs"]["zero"], report["runs"]["mean"]
        self.assertEqual(len(zero), 9)
        self.assertGreater(min(zero), 0)
        self.assertAlmostEqual(sum(zero), report["score"], places=5)
        self.assertAlmostEqual(sum(mean), 0, places=5)
        self.assertEqual(np.argmin(mean), 1)
        self.assertEqual(min(mean), -0.006174)

    def test_only_repairing_both_pairs_restores_the_digest(self):
        a, b, c = labs.inventory()["runs"].values()
        self.assertEqual(b["pairs"], a["pairs"][::-1])
        self.assertEqual(a["fingerprint"], b["fingerprint"])
        self.assertNotEqual(a["fingerprint"], c["fingerprint"])
        for export in (a, b, c):
            self.assertEqual(export["class_counts"], [23391])
            self.assertEqual(export["samples"], 2)
