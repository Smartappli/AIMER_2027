import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.count import compare, private_cases
from workshop_ml.count_metrics import iou, metrics


class BenchmarkTests(unittest.TestCase):
    def test_equal_totals_do_not_hide_misses_or_wrong_classes(self):
        truth = [[[[0, 0, 0, 10, 10], [1, 20, 20, 30, 30]]]]
        field = {
            "count": 2,
            "instances": [
                {"class_id": 0, "confidence": 0.9, "bbox_xyxy": [0, 0, 10, 10]},
                {"class_id": 0, "confidence": 0.8, "bbox_xyxy": [0, 0, 10, 10]},
            ],
        }
        quality = metrics({"cases": [{"planes": [field]}]}, truth, ["a", "b"])
        self.assertEqual((quality["mae"], quality["macro_mae"]), (0, 1))
        self.assertEqual((quality["tp"], quality["fp"], quality["fn"]), (1, 1, 1))
        self.assertEqual(quality["precision"], 0.5)
        self.assertEqual(iou((0, 0, 5, 5), (5, 5, 8, 8)), 0)
        anchor = {
            "protocol": {"weights": "abc"},
            "quality": quality,
            "hardware": {},
            "timing_ms": {"median": 100},
        }
        regression = {**anchor, "quality": {**quality, "recall": 0.0}, "timing_ms": {"median": 105}}
        delta = compare(regression, anchor)
        self.assertEqual(delta["regressions"], ["recall"])
        self.assertAlmostEqual(delta["latency_change_percent"], 5)
        self.assertFalse(compare({**anchor, "protocol": {}}, anchor)["comparable"])
        self.assertNotIn(
            "latency_change_percent", compare({**anchor, "hardware": {"cpu": "other"}}, anchor)
        )

    def test_per_plane_count_errors_and_historical_metric_compatibility(self):
        boxes = [[0, 0, 0, 4, 4], [0, 6, 6, 10, 10]]
        empty = {"count": 0, "instances": []}
        detection = {"class_id": 0, "confidence": 0.9, "bbox_xyxy": [0, 0, 2, 4]}
        planes = [empty, empty, {"count": 1, "instances": [detection]}]
        # The last box has exactly 0.5 IoU. The empty prediction on the middle plane misses two.
        score = metrics({"cases": [{"planes": planes}]}, [[[], boxes, boxes[:1]]], ["cell"])
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (1, 0, 2))
        self.assertAlmostEqual(score["exact_count_rate"], 2 / 3)
        self.assertAlmostEqual(score["rmse"], (4 / 3) ** 0.5)
        self.assertAlmostEqual(score["mae"], 2 / 3)
        current = {"protocol": {"revision": 1}, "hardware": {}, "quality": score}
        older = {
            **current,
            "quality": {k: v for k, v in score.items() if k not in ("rmse", "exact_count_rate")},
        }
        self.assertEqual(compare(current, older)["regressions"], [])
        worse = {**current, "quality": {**score, "rmse": 2, "exact_count_rate": 0.0}}
        self.assertCountEqual(compare(worse, current)["regressions"], ["rmse", "exact_count_rate"])

    def test_blank_fields_and_missing_reference_planes(self):
        report = {"cases": [{"planes": [{"count": 0, "instances": []}]}]}
        score = metrics(report, [[[]]], ["cell"])
        self.assertEqual((score["exact_count_rate"], score["rmse"]), (1, 0))
        self.assertIsNone(score["precision"])
        self.assertIsNone(score["recall"])
        with self.assertRaises(ValueError):
            metrics(report, [[[], []]], ["cell"])

    def test_exact_counts_can_have_imprecise_localization(self):
        labels = [[[[0, 0, 0, 10, 10]], []]]
        prediction = {"class_id": 0, "confidence": 0.9, "bbox_xyxy": [2, 0, 12, 10]}
        planes = [{"count": 1, "instances": [prediction]}, {"count": 0, "instances": []}]
        score = metrics({"cases": [{"planes": planes}]}, labels, ["cell"], localization=True)
        self.assertEqual(
            (score["exact_count_rate"], score["precision"], score["recall"]), (1, 1, 1)
        )
        self.assertEqual((score["precision_iou75"], score["recall_iou75"]), (0, 0))
        self.assertAlmostEqual(score["mean_matched_iou50"], 2 / 3)
        self.assertEqual(score["mean_center_error_px"], 2)
        self.assertEqual(
            score["count_by_density"], {k: {"fields": 1, "mae": 0} for k in ("empty", "1-2")}
        )
        current = {"protocol": {}, "hardware": {}, "quality": score}
        worse = {
            **score,
            "mean_center_error_px": 3,
            "mean_matched_iou50": 0.55,
            "count_by_density": {**score["count_by_density"], "empty": {"fields": 1, "mae": 1}},
        }
        self.assertCountEqual(
            compare({**current, "quality": worse}, current)["regressions"],
            ["mean_center_error_px", "mean_matched_iou50", "MAE density empty"],
        )

    def test_localization_matches_each_reference_once_at_each_threshold(self):
        labels = [[[[0, 0, 0, 10, 10], [1, 0, 0, 10, 10]]]]
        detections = [
            {"class_id": 0, "confidence": 0.8, "bbox_xyxy": [0, 0, 10, 10]},
            {"class_id": 0, "confidence": 0.9, "bbox_xyxy": [2, 0, 12, 10]},
        ]
        field = {"count": 2, "instances": detections}
        score = metrics(
            {"cases": [{"planes": [field]}]}, labels, ["cell", "marker"], localization=True
        )
        self.assertEqual((score["tp"], score["fp"], score["fn"]), (1, 1, 1))
        self.assertEqual((score["precision_iou75"], score["recall_iou75"]), (0.5, 0.5))
        self.assertEqual(score["mean_center_error_px"], 2)
        empty = metrics(
            {"cases": [{"planes": [{"count": 0, "instances": []}]}]},
            [[[]]],
            ["cell"],
            localization=True,
        )
        for key in (
            "precision_iou75",
            "recall_iou75",
            "mean_matched_iou50",
            "mean_center_error_px",
        ):
            self.assertIsNone(empty[key])

    def test_private_benchmark_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "image.png").touch()
            path = root / "data.json"
            record = {"image": "image.png", "planes": [[[0, 0, 0, 5, 5]]]}

            def put():
                path.write_text(json.dumps({"classes": ["a"], "cases": [record]}))

            put()
            cases, labels, names = private_cases(path)
            self.assertEqual(names, ["a"])
            self.assertEqual(cases[0]["image"], root / "image.png")
            self.assertEqual(labels[0], record["planes"])
            record["planes"] = [[[0, 0, 4, 4, 1]]]
            put()
            with self.assertRaises(ValueError):
                private_cases(path)
