import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import nibabel as nib
import numpy as np
import torch
from PIL import Image
from ultralytics import YOLO
from ultralytics.engine.results import Results

from workshop_ml.counting import Instance, count, counter, deduplicate


class Detector:
    names = {0: "cell", 1: "marker"}
    task = "detect"
    count_checkpoint_sha256 = "synthetic-fixture"

    def __init__(self, outputs, masks=None):
        self.outputs = iter(outputs)
        self.masks = iter(masks) if masks else None

    def predict(self, pixels, **options):
        boxes = torch.tensor(next(self.outputs), dtype=torch.float32).reshape(-1, 6)
        masks = next(self.masks) if self.masks else None
        return [Results(orig_img=pixels, path="local", names=self.names, boxes=boxes, masks=masks)]


class CountingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.path = self.dir / "field.png"
        Image.new("RGB", (96, 64)).save(self.path)
        self.result = self.dir / "counts.json"
        torch.set_num_threads(1)

    def test_reconciles_across_tiles_preserves_touching_instances_classes_and_empty_fields(self):
        tile1 = [[42, 8, 50, 16, 0.91, 0], [50, 8, 58, 16, 0.95, 0], [42, 8, 50, 16, 0.90, 1]]
        tile2 = [[10, 8, 18, 16, 0.94, 0], [18, 8, 26, 16, 0.92, 0], [10, 8, 18, 16, 0.92, 1]]
        progress = []
        count(
            [{"image": self.path}] * 2,
            Detector([tile1, tile2, [], []]),
            self.result,
            lambda done, total: progress.append((done, total)),
            tile=64,
            overlap_px=32,
        )
        report = json.loads(self.result.read_text())
        first, second = [case["planes"][0] for case in report["cases"]]
        self.assertEqual(first["by_class"], {"cell": 2, "marker": 1})
        self.assertEqual(first["count"], 3)
        self.assertEqual(second["by_class"], {"cell": 0, "marker": 0})
        self.assertEqual(second["instances"], [])
        self.assertEqual(
            {tuple(obj["bbox_xyxy"]) for obj in first["instances"]},
            {(42, 8, 50, 16), (50, 8, 58, 16)},
        )
        self.assertEqual(progress, [(i, 4) for i in range(5)])

    def test_private_report_associates_each_count_with_its_source_instance(self):
        first_id = "-".join(["b" * 8] * 5)
        second_id = "-".join(["a" * 8] * 5)
        cases = [
            {"image": self.path, "orthanc_instance_id": first_id},
            {"image": self.path, "orthanc_instance_id": second_id},
            {"image": self.path},
        ]
        model = Detector([[], [[1, 1, 6, 6, 0.9, 0]], []])
        count(cases, model, self.result, lambda *_: None)
        first, second, upload = json.loads(self.result.read_text())["cases"]
        counts = {
            case["orthanc_instance_id"]: case["planes"][0]["count"] for case in (first, second)
        }
        self.assertEqual(counts, {first_id: 0, second_id: 1})
        self.assertNotIn("orthanc_instance_id", upload)

    def test_masks_keep_adjacent_cells_with_overlapping_boxes(self):
        model = Detector(
            [[[34, 5, 50, 21, 0.9, 0]], [[2, 5, 18, 21, 0.8, 0], [2, 5, 18, 21, 0.85, 0]]]
        )
        model.task = "segment"
        one = torch.zeros((1, 64, 64))
        one[0, 5:21, 34:42] = 1
        two = torch.zeros((2, 64, 64))
        two[0, 5:21, 2:10] = 1
        two[1, 5:21, 10:18] = 1
        model.masks = iter([one, two])
        report = count([{"image": self.path}], model, self.result, lambda *_: None, 64, 32)
        self.assertEqual(report["cases"][0]["planes"][0]["count"], 2)

    def test_dedup_never_suppresses_two_detections_from_same_tile(self):
        instances = [
            Instance(0, 0.95, (0, 0, 9, 9), (0, 0), None),
            Instance(0, 0.91, (0, 0, 9, 9), (1, 0), None),
            Instance(0, 0.9, (0, 0, 9, 9), (1, 0), None),
            Instance(0, 0.85, (12, 0, 18, 9), (1, 0), None),
        ]
        self.assertEqual(len(deduplicate(instances, 0.5, 32)), 3)

    def test_volume_is_reported_per_slice(self):
        path = self.dir / "vol.nii.gz"
        nib.save(nib.Nifti1Image(np.zeros((12, 8, 2), dtype=np.int16), np.eye(4)), path)
        one = [[1, 1, 6, 6, 0.9, 0]]
        report = count([{"image": path}], Detector([one, one]), self.result, lambda *_: None)
        self.assertEqual([p["count"] for p in report["cases"][0]["planes"]], [1, 1])
        self.assertNotIn("count", report["cases"][0])

    def test_real_ultralytics_checkpoints_predict_offline(self):
        for config in ("yolo11n.yaml", "yolo11n-seg.yaml"):
            with self.subTest(config=config):
                path = self.dir / "checkpoint.pt"
                YOLO(config).save(path)
                from review_fixtures import pin_fixture

                pin_fixture(path)
                model = counter(path)
                report = count(
                    [{"image": self.path}], model, self.result, lambda *_: None, 64, 16, 1
                )
                self.assertEqual(len(report["checkpoint_sha256"]), 64)
                self.assertEqual(report["cases"][0]["planes"][0]["count"], 0)
        with self.assertRaises(ValueError):
            counter(self.dir / "missing.pt")
        with (
            patch("workshop_ml.counting.YOLO", return_value=SimpleNamespace(task="classify")),
            self.assertRaises(ValueError),
        ):
            counter(path)

        with patch("workshop_ml.counting.YOLO") as loader:
            path.with_suffix(".pt.sha256").write_text("0" * 64)
            with self.assertRaises(ValueError):
                counter(path)
            path.with_suffix(".pt.sha256").unlink()
            with self.assertRaises(ValueError):
                counter(path)
            loader.assert_not_called()

    def test_invalid_predictions_and_settings(self):
        saturated = Detector([[[2, 2, 4, 4, 1, 0]]])
        with (
            patch("workshop_ml.counting.MAX_DETECTIONS", 1),
            self.assertRaisesRegex(ValueError, "per-tile limit"),
        ):
            count([{"image": self.path}], saturated, self.result, lambda *_: None)
        model = Detector([[[2, 2, 2, 2, 1, 0], [2, 2, 4, 4, 1, 0]]])
        model.task = "segment"
        with self.assertRaises(ValueError):
            count([{"image": self.path}], model, self.result, lambda *_: None)
        model = Detector([[[2, 2, 2, 2, 1, 0], [2, 2, 4, 4, 1, 0]]], [torch.zeros((2, 64, 96))])
        report = count([{"image": self.path}], model, self.result, lambda *_: None)
        self.assertEqual(report["cases"][0]["planes"][0]["count"], 0)
        with self.assertRaises(ValueError):
            count([], model, self.result, lambda *_: None)
