"""Regression checks for the imaging benchmark and its public synthetic fixtures."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import torch

from benchmarks.reporting import append_record, previous
from benchmarks.vision import (
    TOLERANCES,
    augmentation_effect,
    boundary_f1,
    classification_scores,
    fit_classifier,
    measure,
    phantom_split,
    regressions,
    segmentation_scores,
)
from workshop_ml.explain import class_occlusion


class VisionBenchmarkTests(unittest.TestCase):
    def test_seeded_augmentation_keeps_labels_and_aligned_binary_masks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw, masks, labels, source = phantom_split(root / "plain", 274, 4)
            view, moved, targets, same_source = phantom_split(
                root / "aug", 274, 4, augmentation_seed=143
            )
            repeat = phantom_split(root / "repeat", 274, 4, augmentation_seed=143)
            alternate = phantom_split(root / "alternate", 274, 4, augmentation_seed=978)
            control = phantom_split(root / "control", 274, 4)
        self.assertEqual(source, same_source)
        self.assertTrue(torch.equal(labels, targets))
        self.assertTrue(torch.equal(view, repeat[0]) and torch.equal(moved, repeat[1]))
        self.assertFalse(torch.equal(view, alternate[0]))
        self.assertFalse(torch.equal(raw, view))
        self.assertFalse(torch.equal(masks, moved))
        self.assertEqual(moved.unique().tolist(), [0, 1])
        self.assertTrue(torch.equal(view.amax(1) > 0.5, moved[:, 0].bool()))
        self.assertFalse(moved[labels == 0].any())
        self.assertTrue(torch.equal(raw, control[0]) and torch.equal(masks, control[1]))

    def test_paired_effect_requires_identical_commit_and_clean_holdout(self):
        control = {
            "commit": "r1",
            "protocol": {"evaluation_sha256": "heldout"},
            "quality": dict.fromkeys(TOLERANCES, 0.8),
        }
        treatment = {
            **control,
            "protocol": {**control["protocol"], "augmentation": {"seed": 143}},
            "quality": {**control["quality"], "dice": 0.9},
        }
        effect = augmentation_effect(treatment, control)
        self.assertAlmostEqual(effect["dice"], 0.1)
        self.assertEqual(effect["macro_f1"], 0.0)
        for wrong in (
            {**control, "commit": "r2"},
            {**control, "protocol": {"evaluation_sha256": "other"}},
            treatment,
        ):
            with self.assertRaisesRegex(ValueError, "same commit"):
                augmentation_effect(treatment, wrong)

    def test_class_occlusion_keeps_target_fixed_and_locates_the_influential_region(self):
        class RegionClassifier(torch.nn.Module):
            def forward(self, x):
                feature = x[:, 0, :2, :2].mean(dim=(1, 2)) - 0.5
                return torch.stack((-feature, feature), dim=1)

        model = RegionClassifier()
        field = torch.zeros(3, 4, 4)
        field[:, :2, :2] = 1
        report = class_occlusion(model, field, ["empty", "marker"], grid=2)
        self.assertEqual(report["target"], "marker")
        self.assertAlmostEqual(sum(report["class_probabilities"].values()), 1)
        self.assertEqual(report["cells"][0]["box_xyxy"], [0, 0, 2, 2])
        self.assertGreater(report["cells"][0]["probability_drop"], 0.3)
        self.assertEqual([x["probability_drop"] for x in report["cells"][1:]], [0, 0, 0])
        with self.assertRaisesRegex(ValueError, "prediction"):
            class_occlusion(model, field, ["wrong"])
        with self.assertRaisesRegex(ValueError, "grid"):
            class_occlusion(model, field, ["empty", "marker"], grid=5)

    def test_partial_segmentation_and_spurious_foreground_on_empty_images(self):
        truth = torch.tensor([[[[1, 1, 0, 0]]], [[[0, 0, 0, 0]]], [[[0, 0, 0, 0]]]])
        pred = torch.tensor([[[[0, 1, 1, 0]]], [[[0, 0, 0, 1]]], [[[0, 0, 0, 0]]]])
        q = segmentation_scores(pred, truth)
        self.assertAlmostEqual(q["dice"], 0.5)
        self.assertAlmostEqual(q["iou"], 1 / 3)
        self.assertEqual(q["empty_false_positive_rate"], 0.5)
        self.assertAlmostEqual(q["pixel_precision"], 1 / 3)
        self.assertAlmostEqual(q["pixel_sensitivity"], 0.5)
        self.assertAlmostEqual(q["pixel_specificity"], 0.8)
        perfect = segmentation_scores(truth, truth)
        self.assertTrue(all(v == 1 for k, v in perfect.items() if k != "empty_false_positive_rate"))
        self.assertEqual(perfect["empty_false_positive_rate"], 0.0)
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
        absent = list(q["per_class"].values())[2]
        self.assertEqual(
            absent, {"support": 1, "precision": 0, "sensitivity": 0, "specificity": 1, "f1": 0}
        )
        self.assertAlmostEqual(list(q["per_class"].values())[0]["specificity"], 0.5)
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

    def test_boundary_f1_allows_one_pixel_including_diagonals_and_image_edges(self):
        reference = torch.zeros(1, 1, 7, 7)
        reference[0, 0, 0, 0] = 1
        nearby, distant, empty = (torch.zeros_like(reference) for _ in range(3))
        nearby[0, 0, 1, 1] = 1
        distant[0, 0, 2, 0] = 1
        self.assertEqual(boundary_f1(reference, reference), 1)
        self.assertEqual(boundary_f1(nearby, reference), 1)
        self.assertEqual(boundary_f1(distant, reference), 0)
        self.assertEqual(boundary_f1(empty, empty), 1)
        self.assertEqual(boundary_f1(reference, empty), 0)

    def test_low_contrast_gate_detects_calibration_and_boundary_regressions(self):
        quality = dict.fromkeys(TOLERANCES, 0.8) | {
            "multiclass_brier": 0.25,
            "boundary_f1_px1": 0.7,
        }
        reference = {"protocol": {"evaluation_contrast": {"factor": 0.6}}, "quality": quality}
        worse = {
            **reference,
            "quality": {**quality, "multiclass_brier": 0.31, "boundary_f1_px1": 0.64},
        }
        self.assertCountEqual(
            regressions(worse, reference), ["boundary_f1_px1", "multiclass_brier"]
        )

    def test_low_contrast_uses_the_measured_reference_for_the_same_cpu_and_libraries(self):
        quality = dict.fromkeys(TOLERANCES, 0.8) | {
            "multiclass_brier": 0.25,
            "boundary_f1_px1": 0.14,
        }
        protocol = {"evaluation_contrast": {"factor": 0.6}}
        local = {
            "hardware": {"cpu": "local"},
            "versions": {"torch": "1"},
            "quality": {**quality, "boundary_f1_px1": 0.23},
        }
        reference = {"protocol": protocol, "quality": quality, "runtime_references": [local]}
        current = {
            "protocol": protocol,
            "hardware": local["hardware"],
            "versions": local["versions"],
            "quality": quality,
        }
        self.assertEqual(regressions(current, reference), ["boundary_f1_px1"])
        self.assertEqual(regressions({**current, "hardware": {"cpu": "hosted"}}, reference), [])
        self.assertEqual(regressions({**current, "versions": {"torch": "2"}}, reference), [])
