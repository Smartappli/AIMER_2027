from unittest import TestCase

from coverage_quality import summarize


class CoverageGateTests(TestCase):
    def test_strong_line_coverage_cannot_mask_a_branch_regression(self):
        counts = {"Lignes": (100, 100), "Branches": (17, 20), "Global": (117, 120)}
        previous = {"Lignes": (100, 100), "Branches": (18, 20), "Global": (118, 120)}
        summary, passed = summarize(counts, previous, 90)
        self.assertFalse(passed)
        self.assertIn("| Branches | 17 / 20 | 85.00 % | -5.00 |", summary)

    def test_gate_compares_raw_counts_before_rounding(self):
        for hits, expected in ((90000, True), (89999, False)):
            with self.subTest(hits=hits):
                summary, passed = summarize({"Lignes": (hits, 100000)}, {}, 90)
                self.assertEqual(passed, expected)
                self.assertIn("90.00 % | —", summary)

    def test_a_module_set_without_branches_has_no_branch_percentage(self):
        summary, passed = summarize({"Lignes": (9, 10), "Branches": (0, 0)}, {}, 90)
        self.assertTrue(passed)
        self.assertIn("| Branches | 0 / 0 | — | — |", summary)
