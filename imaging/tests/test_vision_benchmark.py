"""Regression checks for the imaging benchmark and its public synthetic fixtures."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import torch

from benchmarks.reporting import append_record, previous
from benchmarks.vision import (
    TOLERANCES,
    classification_scores,
    fit_classifier,
    measure,
    phantom_split,
    regressions,
    segmentation_scores,
)


class VisionBenchmarkTests(unittest.TestCase):
    def test_partial_segmentation_and_spurious_foreground_on_empty_images(self):
        truth = torch.tensor([[[[1, 1, 0, 0]]], [[[0, 0, 0, 0]]], [[[0, 0, 0, 0]]]])
        pred = torch.tensor([[[[0, 1, 1, 0]]], [[[0, 0, 0, 1]]], [[[0, 0, 0, 0]]]])
        q = segmentation_scores(pred, truth)
        self.assertAlmostEqual(q["dice"], 0.5)
        self.assertAlmostEqual(q["iou"], 1 / 3)
        self.assertEqual(q["empty_false_positive_rate"], 0.5)
        self.assertEqual(
            segmentation_scores(truth, truth),
            {"dice": 1.0, "iou": 1.0, "empty_false_positive_rate": 0.0},
        )
        self.assertEqual(segmentation_scores(torch.zeros_like(truth), truth)["dice"], 0.0)
        with self.assertRaisesRegex(ValueError, "aligned"):
            segmentation_scores(pred[:, :, :, :2], truth)
        with self.assertRaisesRegex(ValueError, "foreground and empty"):
            segmentation_scores(pred[1:], truth[1:])

    def test_majority_predictions_do_not_conceal_a_missing_class(self):
        truth = torch.tensor([0, 0, 0, 0, 1, 2])
        pred = torch.tensor([0, 0, 0, 0, 1, 0])
        q = classification_scores(pred, truth)
        self.assertEqual(q["confusion_matrix"], [[4, 0, 0], [0, 1, 0], [1, 0, 0]])
        self.assertAlmostEqual(q["accuracy"], 5 / 6)
        self.assertAlmostEqual(q["balanced_accuracy"], 2 / 3)
        self.assertAlmostEqual(q["macro_f1"], (8 / 9 + 1) / 3)
        self.assertEqual(classification_scores(truth, truth)["macro_f1"], 1)
        with self.assertRaisesRegex(ValueError, "reference classes"):
            classification_scores(pred[:4], truth[:4])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            classification_scores(torch.full_like(pred, 3), truth)

    def test_joint_preprocessing_preserves_shapes_and_evaluation_split_is_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            images, masks, labels, fingerprint = phantom_split(root / "test", 42, 2)
            repeat = phantom_split(root / "repeat", 42, 2)
            train = phantom_split(root / "train", 124, 2)
        self.assertEqual(fingerprint, repeat[-1])
        self.assertNotEqual(fingerprint, train[-1])
        self.assertTrue(torch.equal(images, repeat[0]))
        self.assertTrue(torch.equal(masks, repeat[1]))
        self.assertEqual(tuple(images.shape), (6, 3, 64, 64))
        self.assertEqual(labels.tolist(), [0, 1, 2, 0, 1, 2])
        self.assertTrue(torch.equal(images.amax(dim=1) > 0.6, masks[:, 0].bool()))
        self.assertFalse(masks[labels == 0].any())
        self.assertTrue(masks[labels != 0].flatten(1).any(1).all())

    def test_real_timm_classifier_keeps_image_predictions_when_batch_order_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            images, _, labels, _ = phantom_split(Path(tmp) / "train", 58, 2)
            heldout, _, _, _ = phantom_split(Path(tmp) / "eval", 780, 1)
        torch.set_num_threads(1)
        with torch.random.fork_rng(devices=[]), patch("benchmarks.vision.EPOCHS", 1):
            torch.manual_seed(41)
            model = fit_classifier(images, labels)
        result, timing = measure(model, heldout, 2)
        self.assertEqual(tuple(result.shape), (3, 3))
        self.assertEqual(len(timing["samples"]), 2)
        self.assertTrue(torch.isfinite(result).all())
        with torch.inference_mode():
            torch.testing.assert_close(model(heldout.flip(0)).flip(0), result)

    def test_gate_compares_the_same_protocol_and_handles_both_metric_directions(self):
        quality = dict.fromkeys(TOLERANCES, 0.8)
        reference = {"commit": "old", "protocol": {"revision": 1}, "quality": quality}
        good = {**reference, "commit": "new"}
        self.assertEqual(regressions(good, reference), [])
        bad = {
            **good,
            "quality": {**quality, "dice": 0.4, "macro_f1": 0.5, "empty_false_positive_rate": 1.0},
        }
        self.assertCountEqual(
            regressions(bad, reference), ["dice", "macro_f1", "empty_false_positive_rate"]
        )
        other = {**reference, "protocol": {"revision": 2}}
        with self.assertRaisesRegex(ValueError, "protocol mismatch"):
            regressions(good, other)
        history = append_record([reference, other, good], bad)
        self.assertEqual(history, [reference, other, bad])
        self.assertEqual(previous(history, good), reference)
        self.assertIsNone(previous([good, other], good))

    def test_nonfinite_outputs_reject_the_measurement(self):
        model = torch.nn.Identity()
        with self.assertRaisesRegex(ValueError, "Non-finite"):
            measure(model, torch.tensor([float("nan")]), 1)
