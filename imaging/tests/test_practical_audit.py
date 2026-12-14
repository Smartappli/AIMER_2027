"""Check the trade-offs and boundary cases behind labs 25–32."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from benchmarks import practical_audit_images as images
from benchmarks import practical_audit_sources as sources
from benchmarks import practical_audit_tables as tables
from workshop_ml.fixed_point import SCALE, encode


class AuditLabTests(unittest.TestCase):
    def test_source_mismatch_fails_before_writing_samples(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "coins.png").write_bytes(b"incorrect")
            with patch.object(sources, "DATA", root / "export"), self.assertRaises(ValueError):
                sources.prepare(root)
            self.assertFalse((root / "export").exists())

    def test_highest_threshold_that_merges_the_two_middle_proposals(self):
        report = images.stitch()
        self.assertAlmostEqual(report["iou"], 38 / 56, places=5)
        for key in ("0.4", "0.6"):
            self.assertEqual(report["runs"][key]["kept"], [0, 1, 3])
        self.assertEqual(len(report["runs"]["0.8"]["kept"]), 4)

    def test_a_valid_crop_box_can_still_be_displaced(self):
        runs = images.crop()["runs"]
        self.assertFalse(runs["0/0"]["valid"])
        self.assertTrue(runs["60/60"]["valid"])
        self.assertEqual(runs["60/60"]["error"], 20)
        self.assertEqual(runs["80/60"], {"valid": True, "error": 0, "box": [30, 21, 117, 242]})

    def test_best_mean_loses_one_digit(self):
        a, b, c = images.paired()["runs"].values()
        self.assertEqual(a["lost"], 1)
        self.assertGreater(a["candidate"], b["candidate"])
        self.assertEqual(b, {"baseline": 0.7809, "candidate": 0.8064, "lost": 0})
        self.assertLess(c["candidate"], c["baseline"])

    def test_one_label_per_patch(self):
        report = images.target()
        self.assertEqual([band[4] for band in report["bands"]], [92, 112, 118, 85])
        self.assertEqual(set(report["classes"]), {1, 2, 3, 4, 5, 7})
        self.assertEqual([r["annotated"] for r in report["runs"].values()], [0, 6, 0])

    def test_smallest_restoration_and_nonmonotonic_shift(self):
        report = tables.balance()
        self.assertEqual(report["original"], [70] * 3)
        runs = report["runs"]
        self.assertEqual([n for n, r in runs.items() if r["accepted"]], ["20", "30", "40"])
        self.assertAlmostEqual(runs["20"]["points"], 100 * (70 / 170 - 1 / 3), places=4)
        self.assertGreater(runs["40"]["points"], runs["30"]["points"])

    def test_encoding_limits_and_restored_units(self):
        np.testing.assert_array_equal(encode([-32, 0, 32]), [-32 * SCALE, 0, 32 * SCALE])
        for bad in (np.nan, np.inf, -32.01, 32.01):
            with self.assertRaises(ValueError):
                encode([bad])
        runs = tables.fixed()["runs"]
        self.assertIsNone(runs["2"]["micro_error"])
        self.assertEqual(runs["4"]["micro_error"], 0.2136)
        self.assertEqual(runs["8"]["micro_error"], 3.6011)

    def test_duplicate_number_is_not_a_confirmed_cell(self):
        runs = tables.cell()["runs"]
        self.assertEqual(runs["2/3"]["value"], runs["5/4"]["value"])
        self.assertEqual([k for k, r in runs.items() if r["confirmed"]], ["2/3"])

    def test_quote_must_be_unique_and_contain_the_number(self):
        runs = tables.citation()["runs"]
        self.assertEqual(runs["A/18"]["status"], "ambiguous")
        self.assertEqual(runs["B/18"]["status"], "unsupported")
        self.assertEqual(runs["C/15"]["status"], "unsupported")
        self.assertEqual([k for k, r in runs.items() if r["status"] == "supported"], ["C/18"])
