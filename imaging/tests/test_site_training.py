import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import torch
from PIL import Image, ImageDraw
from safetensors import safe_open
from safetensors.torch import load_file, save_file
from ultralytics import YOLO

from workshop_ml import site_training, worker
from workshop_ml.averaging import average_checkpoints
from workshop_ml.training import network, save_model


class SiteTrainingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = self.root / "hospital-b"
        self.data.mkdir()
        patcher = patch.dict(
            os.environ,
            {
                "SITE_DATASETS_DIR": str(self.root),
                "COUNT_TRAIN_SIZE": "64",
                "OMP_NUM_THREADS": "1",
                "YOLO_OFFLINE": "true",
            },
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        torch.set_num_threads(1)

    def test_segmentation_continues_from_approved_weights_on_both_sites(self):
        parent = self.root / "seed.safetensors"
        seed = network()
        save_model(seed, parent, "resnet18", "unet")
        for idx, name in enumerate(("hospital-a", "hospital-b")):
            directory = self.root / name
            directory.mkdir(exist_ok=True)
            image = Image.new("L", (64, 64), 100 + idx * 50)
            image.save(directory / "image.png")
            Image.new("L", (64, 64), idx * 255).save(directory / "mask.png")
            (directory / "manifest.json").write_text(
                json.dumps({"cases": [{"image": "image.png", "mask": "mask.png"}]})
            )
            destination = directory / "trained.safetensors"
            worker.compute(
                {
                    "task": "segment",
                    "encoder": "resnet18",
                    "decoder": "unet",
                    "epochs": 1,
                    "dataset": name,
                },
                [],
                destination,
                lambda *_: None,
                parent=parent,
            )
            with safe_open(destination, framework="pt") as tensors:
                self.assertEqual(tensors.metadata()["training_examples"], "1")
            self.assertTrue(
                any(
                    not torch.equal(val, load_file(str(destination))[key])
                    for key, val in seed.state_dict().items()
                )
            )
            parent = destination
        with self.assertRaises(ValueError):
            site_training.dataset_directory("../other")
        with self.assertRaises(ValueError):
            site_training.restore(seed, parent, {"encoder": "resnet34"})

    def test_ultralytics_detector_fine_tuning_and_class_checks(self):
        fixtures = Path(__file__).resolve().parents[1] / "benchmarks"
        template = self.root / "trusted.pt"
        local = YOLO(str(fixtures / "tiny.yaml"))
        local.model.load_state_dict(load_file(str(fixtures / "phantoms.safetensors")))
        local.model.names = {0: "cell", 1: "marker"}
        local.save(template)
        from review_fixtures import pin_fixture

        pin_fixture(template)
        for sub in ("images/train", "labels/train"):
            (self.data / sub).mkdir(parents=True)
        for i in range(2):
            img = Image.new("RGB", (64, 64))
            ImageDraw.Draw(img).rectangle([16, 16, 48, 48], fill="white")
            img.save(self.data / f"images/train/{i}.png")
            (self.data / f"labels/train/{i}.txt").write_text(f"{i} 0.5 0.5 0.5 0.5\n")
        spec = self.data / "data.yaml"
        spec.write_text("train: images/train\nnames: [cell, marker]\n")
        p1, p2 = (self.root / n for n in ("first.safetensors", "second.safetensors"))
        tracker = MagicMock()
        job = {"task": "train_counter", "dataset": self.data.name, "epochs": 1}
        with patch.dict(os.environ, {"COUNT_WEIGHTS": str(template)}):
            worker.compute(job, [], p1, lambda *_: None, tracking=tracker)
            worker.compute(job, [], p2, lambda *_: None, parent=p1)
            with safe_open(p2, framework="pt") as f:
                self.assertEqual(f.metadata()["training_examples"], "2")
                self.assertEqual(f.metadata()["task"], "ultralytics-detect")
            self.assertFalse(
                torch.equal(
                    load_file(str(p1))["model.0.conv.weight"],
                    load_file(str(p2))["model.0.conv.weight"],
                )
            )
            tracker.metric.assert_called_once()
            spec.write_text("train: images/train\nnames: [marker, cell]\n")
            with self.assertRaises(ValueError):
                worker.compute(job, [], p2, lambda *_: None, parent=p1)
        file = self.root / "file"
        file.write_text("test")
        with self.assertRaises(ValueError):
            site_training.dataset_directory("file")

    def test_weighted_flower_round_rejects_mismatched_updates_and_keeps_buffers(self):
        model = torch.nn.BatchNorm1d(2)
        seed = self.root / "seed"
        out = self.root / "out"
        metadata = {"task": "test"}
        save_file(model.state_dict(), str(seed), metadata=metadata)
        files = []
        for i in (1, 3):
            site = self.root / str(i)
            state = {k: torch.full_like(v, i) for k, v in model.state_dict().items()}
            save_file(state, str(site), metadata={**metadata, "training_examples": str(i)})
            files.append(site)
        counted = []
        average_checkpoints(
            model, seed, files, out, lambda n, total: counted.append((n, total)), [1, 3]
        )
        self.assertEqual(load_file(str(out))["weight"].tolist(), [2, 2])
        self.assertEqual(load_file(str(out))["running_mean"].tolist(), [0, 0])
        self.assertEqual(counted[-1], (2, 2))
        with self.assertRaises(ValueError):
            average_checkpoints(model, seed, files[:1], out, lambda *_: None, [1])
        for change in ({"task": "different"}, {"training_examples": "0"}):
            save_file(state, str(site), metadata={**metadata, "training_examples": "2", **change})
            with self.assertRaises(ValueError):
                average_checkpoints(model, seed, files, out, lambda *_: None, [1, 3])
        state["weight"].fill_(float("nan"))
        save_file(state, str(site), metadata={**metadata, "training_examples": "2"})
        with self.assertRaises(ValueError):
            average_checkpoints(model, seed, files, out, lambda *_: None, [1, 2])
