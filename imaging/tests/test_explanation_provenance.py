import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import torch
from PIL import Image, ImageDraw
from safetensors.torch import save_file

from benchmarks import vision
from workshop_ml import explain


class ExplanationProvenanceTests(unittest.TestCase):
    def test_digest_binds_the_chw_shape_dtype_and_little_endian_values(self):
        image = torch.tensor([[[0.25, 1.0]]], dtype=torch.float32)
        expected = hashlib.sha256(b"<f4:1,1,2\n" + struct.pack("<ff", 0.25, 1.0)).hexdigest()
        self.assertEqual(
            explain.tensor_fingerprint(image),
            {"sha256": expected, "shape_chw": [1, 1, 2], "dtype": "<f4"},
        )
        self.assertNotEqual(explain.tensor_fingerprint(image.permute(0, 2, 1))["sha256"], expected)

    def test_source_window_and_roi_identify_the_scored_region_after_resize(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            network = torch.nn.Conv2d(3, 1, 1)
            checkpoint = root / "tiny.safetensors"
            save_file(
                network.state_dict(),
                str(checkpoint),
                metadata={"task": "binary-segmentation", "encoder": "tiny", "decoder": "tiny"},
            )
            size = (580, 80)
            Image.new("RGB", size, (0, 255, 0)).save(root / "image.png")
            inputs, rois = [], []
            # The second source window spans just 68 x 80 pixels and resizes to 128 x 128.
            for index, (left, right) in enumerate(((512, 545), (546, 579))):
                mask = Image.new("L", size)
                ImageDraw.Draw(mask).rectangle((left, 0, right, 79), fill=255)
                mask.save(root / "mask.png")
                output = root / str(index)
                with patch.object(explain, "network", return_value=network):
                    explain.explain(checkpoint, root / "image.png", root / "mask.png", 1, output)
                report = json.loads((output / "explanation.json").read_bytes())
                self.assertEqual(report["window"], [0, 512, 0, 68, 80])
                self.assertEqual(
                    report["source_window"],
                    {"plane": 0, "x": 512, "y": 0, "width": 68, "height": 80},
                )
                self.assertEqual(report["size_wh"], [128, 128])
                self.assertEqual(report["cell_coordinate_space"], "model_input_pixels")
                self.assertEqual(report["box_convention"], "xyxy_half_open")
                self.assertFalse((output / "field.png").exists())
                with Image.open(output / "roi.png") as rendered:
                    self.assertEqual(rendered.size, (128, 128))
                    self.assertEqual(rendered.getpixel((0, 0)), 255 if index == 0 else 0)
                    self.assertEqual(rendered.getpixel((127, 0)), 0 if index == 0 else 255)
                    bits = bytes(value // 255 for value in rendered.tobytes())
                expected_roi = hashlib.sha256(b"|u1:1,128,128\n" + bits).hexdigest()
                self.assertEqual(report["roi"]["foreground_pixels"], 128 * 64)
                self.assertEqual(report["roi"]["sha256"], expected_roi)
                inputs.append(report["input_tensor"]["sha256"])
                rois.append(expected_roi)
            self.assertEqual(inputs[0], inputs[1])
            self.assertNotEqual(rois[0], rois[1])

    def test_classifier_digest_covers_weights_and_buffers_in_name_order(self):
        model = torch.nn.Module()
        model.register_parameter("weight", torch.nn.Parameter(torch.tensor([0.25])))
        model.register_buffer("steps", torch.tensor(2))
        copied = torch.nn.Module()
        copied.register_buffer("steps", model.steps.clone())
        copied.register_parameter("weight", torch.nn.Parameter(model.weight.detach().clone()))
        expected = hashlib.sha256()
        for name, raw in (
            (b"steps", b"<i8:\n" + struct.pack("<q", 2)),
            (b"weight", b"<f4:1\n" + struct.pack("<f", 0.25)),
        ):
            expected.update(len(name).to_bytes(4, "big") + name + hashlib.sha256(raw).digest())
        self.assertEqual(vision.model_state_sha256(copied), expected.hexdigest())
        self.assertEqual(vision.model_state_sha256(model), expected.hexdigest())
        with torch.no_grad():
            copied.weight.add_(1)
        model.steps.add_(1)
        self.assertNotEqual(vision.model_state_sha256(copied), expected.hexdigest())
        self.assertNotEqual(vision.model_state_sha256(model), expected.hexdigest())

    def test_benchmark_hashes_the_inferred_field_for_each_contrast_condition(self):
        classifier = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fields, _, _, split_hash = vision.phantom_split(root / "expected", vision.TEST_SEED, 6)
            for low_contrast in (False, True):
                output = root / ("low" if low_contrast else "original")
                with (
                    patch.object(vision, "network", return_value=torch.nn.Conv2d(3, 1, 1)),
                    patch.object(vision, "train", side_effect=lambda model, *_: model),
                    patch.object(vision, "fit_classifier", return_value=classifier),
                    patch.object(vision, "commit_id", return_value="fixture"),
                ):
                    vision.evaluate(
                        1,
                        output=output,
                        explain_case=1,
                        explain_grid=2,
                        explain_baseline="zero",
                        low_contrast=low_contrast,
                    )
                report = json.loads(
                    (output / "class-explanation" / "explanation.json").read_bytes()
                )
                expected = fields[1]
                variant = {"variant": "original"}
                if low_contrast:
                    expected = 0.5 + vision.CONTRAST_FACTOR * (expected - 0.5)
                    variant = {
                        "variant": "low-contrast",
                        "factor": vision.CONTRAST_FACTOR,
                        "midpoint": 0.5,
                    }
                self.assertEqual(report["evaluation_contrast"], variant)
                self.assertEqual(report["input_tensor"], explain.tensor_fingerprint(expected))
                self.assertEqual(report["evaluation_sha256"], split_hash)
                self.assertEqual(
                    report["model_state_sha256"], vision.model_state_sha256(classifier)
                )
                self.assertEqual(report["baseline"], "zero")
                self.assertEqual(len(report["cells"]), 4)
