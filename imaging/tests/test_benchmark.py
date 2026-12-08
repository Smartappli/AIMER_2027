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
