"""Regression checks for the four UCI data subsets and their worked solutions."""

import unittest

from benchmarks import practical_analysis as labs


class AnalysisLabTests(unittest.TestCase):
    def test_balanced_split_can_still_share_people(self):
        report = labs.subjects()
        self.assertEqual(len(report["rows"]), 8)
        runs = report["runs"]
        self.assertEqual([row["shared"] for row in runs.values()], [1, 0, 2, 1])
        for key in ("train/test", "test/train"):
            self.assertEqual(runs[key]["train"], runs[key]["test"])
        self.assertEqual(runs["train/test"]["roles"], ["train"] * 4 + ["test"] * 4)

    def test_bootstrap_width_is_not_monotonic(self):
        report = labs.bootstrap()
        self.assertEqual((report["seed"], report["resamples"]), (2027, 2000))
        runs = report["runs"]
        self.assertGreater(runs["10"]["width"], runs["5"]["width"])
        self.assertEqual([n for n, run in runs.items() if run["width"] < 1], ["50"])
        self.assertEqual(runs["50"], {"low": 14.16, "high": 15.1, "mean": 14.64, "width": 0.94})

    def test_better_score_does_not_make_protocols_comparable(self):
        report = labs.protocol()
        self.assertEqual(report["size"], 178)
        runs = report["runs"]
        self.assertEqual([k for k, r in runs.items() if r["match"]], ["2/1"])
        self.assertEqual(runs["2/1"]["correct"], 146)
        self.assertEqual(runs["2/2"]["correct"], 166)
        self.assertEqual(runs["2/2"]["checkpoint_sha256"], runs["2/1"]["checkpoint_sha256"])
        self.assertEqual(runs["1.5/1"]["protocol_sha256"], runs["2/1"]["protocol_sha256"])

    def test_top_hit_alone_is_insufficient(self):
        report = labs.search()
        self.assertEqual(len(report["traits"]), 6)
        runs = report["runs"]
        self.assertEqual(
            [r[0]["animal"] for r in runs.values()], ["bass", "chicken", "penguin", "penguin"]
        )
        self.assertEqual([r[0]["cosine"] for r in runs.values()], [0.839, 0.964, 0.839, 0.965])
        for results in runs.values():
            self.assertEqual({row["animal"] for row in results}, set(report["traits"]))
