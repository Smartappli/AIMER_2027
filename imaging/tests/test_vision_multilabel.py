"""Regression tests for the separate multilabel protocol."""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import numpy as np

from benchmarks import vision_multilabel as bench
from benchmarks.check_multilabel import verify
from benchmarks.multilabel import STATES, dataset, fields, scores


class PhantomTests(unittest.TestCase):
    def test_four_balanced_states_with_visible_objects(self):
        images, targets = fields(274, 48)
        self.assertEqual(images.shape, (192, 64, 64, 3))
        self.assertEqual(images.dtype, np.uint8)
        np.testing.assert_array_equal(targets, np.tile(STATES, (48, 1)))
        for i, colour in enumerate(((202, 91, 97), (82, 194, 163))):
            visible = (images == colour).all(-1).sum((1, 2))
            np.testing.assert_array_equal(visible > 0, targets[:, i])
            self.assertGreater(visible[targets[:, i] == 1].min(), 60)

    def test_deterministic_disjoint_splits(self):
        splits, hashes = dataset(4, 4)
        second, again = dataset(4, 4)
        self.assertEqual(hashes, again)
        self.assertNotEqual(hashes["train"], hashes["test"])
        for name in splits:
            np.testing.assert_array_equal(splits[name][0], second[name][0])
        train, test = ({img.tobytes() for img in pair[0]} for pair in splits.values())
        self.assertTrue(train.isdisjoint(test))

    def test_rejects_leakage_and_empty_split(self):
        with patch("benchmarks.multilabel.fields", return_value=fields(123, 1)):
            with self.assertRaisesRegex(ValueError, "Repeated"):
                dataset(1, 1)
        with self.assertRaises(ValueError):
            fields(10, 0)


class MetricTests(unittest.TestCase):
    def test_perfect_including_empty_and_mixed(self):
        report = scores(STATES, STATES)
        for key in bench.QUALITY:
            expected = 0 if key in ("empty_fpr", "macro_brier", "macro_ece") else 1
            self.assertEqual(report[key], expected, key)
        self.assertEqual(report["micro"]["tp"], 4)

    def test_ties_and_inclusive_threshold(self):
        p = np.full((4, 2), 0.5)
        for y in (STATES, STATES[::-1]):
            report = scores(y, p)
            self.assertEqual(report["mAP"], 0.5)
            self.assertEqual(report["macro_f1"], 2 / 3)
            self.assertEqual(report["macro_specificity"], 0)
            self.assertEqual(report["macro_sensitivity"], 1)
            self.assertEqual(report["macro_ece"], 0)
            self.assertEqual(report["macro_brier"], 0.25)
            self.assertEqual(report["empty_fpr"], 1)
            self.assertEqual(report["exact_match"], 0.25)

    def test_partial_ranking_and_calibration(self):
        # Cell ranking: true, false, true, false. Marker predictions are perfect.
        p = [[0.8, 0], [0.9, 0], [0.1, 1], [0.4, 1]]
        report = scores(STATES, p)
        cell = report["per_label"]["cell"]
        self.assertAlmostEqual(cell["ap"], (1 + 2 / 3) / 2)
        self.assertAlmostEqual(report["mAP"], (cell["ap"] + 1) / 2)
        self.assertEqual([cell[k] for k in ("tp", "fp", "tn", "fn")], [1] * 4)
        self.assertAlmostEqual(cell["ece"], (0.8 + 0.1 + 0.1 + 0.6) / 4)
        self.assertAlmostEqual(cell["brier"], (0.64 + 0.01 + 0.01 + 0.36) / 4)
        self.assertEqual(report["both_recall"], 0)
        self.assertEqual(report["macro_f1"], 0.75)
        self.assertEqual(report["per_label"]["marker"]["reliability"][-1]["bin"], 9)

    def test_micro_and_macro_are_distinct(self):
        report = scores(STATES, [[0, 0], [0, 0], [0, 1], [0, 1]])
        self.assertEqual(report["macro_f1"], 0.5)
        self.assertEqual(report["micro"]["f1"], 2 / 3)

    def test_missing_subgroups_are_not_zero(self):
        report = scores(STATES[1:3], STATES[1:3])
        self.assertIsNone(report["empty_fpr"])
        self.assertIsNone(report["both_recall"])

    def test_rejects_invalid_input(self):
        for p in (np.nan, np.inf, -0.1, 1.01):
            with self.assertRaises(ValueError):
                scores(STATES, np.full((4, 2), p))
        for y, p in (
            ([], []),
            (STATES, STATES[:2]),
            (STATES, np.ones((4, 3))),
            (np.zeros((4, 2)), STATES),
            (np.full((4, 2), 0.9), STATES),
        ):
            with self.assertRaises(ValueError):
                scores(y, p)


class ProtocolTests(unittest.TestCase):
    def test_paired_differences_and_missing_pairs(self):
        runs = [
            dict(seed=s, model=m, data="same", order_sha256=str(s), value=i + s)
            for s in [41, 42]
            for i, m in enumerate(bench.MODELS)
        ]
        with patch.object(bench, "values", side_effect=lambda r: {"test": r["value"]}):
            stats = bench.compare(runs[::-1], [41, 42], "same")
            self.assertEqual(stats["test"]["delta_yolo_minus_resnet"], {"mean": -1, "sd": 0})
            for bad in (
                runs[:-1],
                runs + runs[:1],
                [runs[0] | {"data": "other"}, *runs[1:]],
                [runs[0] | {"order_sha256": "other"}, *runs[1:]],
            ):
                with self.assertRaises(ValueError):
                    bench.compare(bad, [41, 42], "same")

    def test_reject_older_ultralytics(self):
        with patch.object(bench, "version", return_value="8.4.255"):
            with self.assertRaisesRegex(RuntimeError, "8.4.260"):
                bench.versions()

    def test_history_and_parameters_protected(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(io.StringIO()):
            history = Path(tmp, "run.json")
            history.write_text("unchanged")
            for args in (
                ["--output", tmp],
                ["--repeats", "0"],
                ["--seeds", "41", "41"],
                ["--seeds", "-1"],
            ):
                with self.assertRaises(SystemExit):
                    bench.main(args)
            self.assertEqual(history.read_text(), "unchanged")

    @unittest.skipUnless(os.getenv("AIMER_MULTILABEL_INTEGRATION") == "1", "opt-in CPU run")
    def test_real_models_end_to_end(self):
        recipe = dict(
            bench.RECIPE, train_per_state=3, test_per_state=2, epochs=1, warmup=2, repeats=4
        )
        record = bench.evaluate(recipe, [41])
        for row in record["runs"]:
            self.assertEqual(len(row["epoch_bce"]), 1)
            self.assertTrue(np.isfinite(row["epoch_bce"]).all())
            self.assertGreater(row["peak_rss_mib"], 0)
            self.assertGreater(row["inference"]["median_ms"], 0)
            self.assertEqual(len(row["inference"]["samples_ms"]), 4)
            self.assertEqual(row["quality"], scores(record["test_truth"], row["probabilities"]))
            self.assertEqual(np.shape(row["probabilities"]), (8, 2))
        self.assertIsNone(record["comparison"]["mAP"]["resnet18"]["sd"])
        self.assertIn("YOLO26n-cls", bench.summary(record))
        verify(record)
        record["runs"][0]["quality"]["mAP"] = -1
        with self.assertRaisesRegex(ValueError, "Quality"):
            verify(record)


if __name__ == "__main__":
    unittest.main()
