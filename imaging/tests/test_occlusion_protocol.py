import unittest
from unittest.mock import patch

import torch

from workshop_ml import explain


class PixelClassifier(torch.nn.Module):
    def __init__(self, y, x):
        super().__init__()
        self.y, self.x = y, x

    def forward(self, image):
        feature = image[:, 0, self.y, self.x]
        return torch.stack((torch.zeros_like(feature), feature), dim=1)


class OcclusionProtocolTests(unittest.TestCase):
    def test_fill_values_and_signed_effects_on_an_odd_image(self):
        image = torch.ones(3, 5, 7)
        image[0, 0, 0] = 0.25
        image[1] = 0.5
        image[2] = 0.0
        model = PixelClassifier(0, 0)
        classes = ["background", "marker"]
        report = explain.class_occlusion(model, image, classes, grid=2)
        self.assertEqual(report["method"], "mean-filled patch occlusion")
        self.assertEqual(report["grid"], 2)
        self.assertEqual(report["baseline"], "mean")
        self.assertEqual(report["box_convention"], "xyxy_half_open")
        self.assertEqual(report["cell_coordinate_space"], "model_input_pixels")
        self.assertEqual(report["probability_drop_definition"], "original_minus_occluded")
        self.assertEqual(report["size_wh"], [7, 5])
        self.assertEqual(report["fill_values"], image.mean(dim=(1, 2)).tolist())
        self.assertEqual(
            [cell["box_xyxy"] for cell in report["cells"]],
            [[0, 0, 3, 2], [3, 0, 7, 2], [0, 2, 3, 5], [3, 2, 7, 5]],
        )
        original = torch.tensor(0.25).sigmoid().item()
        replaced = image[0].mean().sigmoid().item()
        self.assertAlmostEqual(report["cells"][0]["probability_drop"], original - replaced)
        self.assertLess(report["cells"][0]["probability_drop"], 0)

        zero = explain.class_occlusion(model, image, classes, grid=2, baseline="zero")
        self.assertEqual(zero["method"], "zero-filled patch occlusion")
        self.assertEqual(zero["fill_values"], [0.0, 0.0, 0.0])
        self.assertAlmostEqual(zero["cells"][0]["probability_drop"], original - 0.5)
        self.assertGreater(zero["cells"][0]["probability_drop"], 0)

    def test_influence_moves_with_the_model_and_vanishes_for_constant_predictions(self):
        image = torch.ones(3, 4, 4)
        for position, expected_cell in [((0, 0), 0), ((3, 3), 3)]:
            with self.subTest(position=position):
                report = explain.class_occlusion(
                    PixelClassifier(*position), image, ["empty", "marker"], grid=2, baseline="zero"
                )
                self.assertEqual(
                    [i for i, cell in enumerate(report["cells"]) if cell["probability_drop"] != 0],
                    [expected_cell],
                )

        class Constant(torch.nn.Module):
            def forward(self, image):
                return image.new_zeros((image.shape[0], 2))

        flat = explain.class_occlusion(Constant(), image, ["empty", "marker"], baseline="zero")
        self.assertEqual([cell["probability_drop"] for cell in flat["cells"]], [0.0] * 16)

    def test_segmentation_keeps_the_annotated_pixels_as_its_target(self):
        image = torch.ones(3, 4, 4)
        mask = torch.zeros(1, 4, 4, dtype=torch.bool)
        mask[:, :2, :2] = True

        class FirstChannel(torch.nn.Module):
            def forward(self, x):
                return x[:, :1]

        report, original = explain.occlusion(FirstChannel(), image, mask, grid=2, baseline="zero")
        drop = torch.tensor(1.0).sigmoid().item() - 0.5
        self.assertAlmostEqual(report["cells"][0]["probability_drop"], drop)
        self.assertEqual([cell["probability_drop"] for cell in report["cells"][1:]], [0.0] * 3)
        self.assertEqual(original.shape, mask.shape)

    def test_nonfinite_input_and_logits_are_rejected(self):
        image = torch.ones(3, 4, 4)
        mask = torch.ones(1, 4, 4)
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                bad = image.clone()
                bad[0, 1, 1] = value
                with self.assertRaisesRegex(ValueError, "finite input"):
                    explain.class_occlusion(PixelClassifier(0, 0), bad, ["a", "b"])
                with self.assertRaisesRegex(ValueError, "finite input"):
                    explain.occlusion(torch.nn.Identity(), bad, mask)
                bad_mask = mask.clone()
                bad_mask[0, 0, 0] = value
                with self.assertRaisesRegex(ValueError, "finite foreground mask"):
                    explain.occlusion(torch.nn.Identity(), image, bad_mask)

        with self.assertRaisesRegex(ValueError, "aligned"):
            explain.occlusion(torch.nn.Identity(), image, mask[:, :-1])

        class NonfiniteAfterMasking(torch.nn.Module):
            def forward(self, x):
                # The original passes. Only a perturbed image has a nonfinite logit.
                return 1 / x[:, :1]

        with self.assertRaisesRegex(ValueError, "segmentation prediction"):
            explain.occlusion(NonfiniteAfterMasking(), image, mask, grid=2, baseline="zero")

    def test_invalid_protocol_and_cli_forwarding(self):
        image = torch.ones(3, 4, 4)
        for grid in (0, True, 2.5, 5):
            with self.subTest(grid=grid), self.assertRaisesRegex(ValueError, "grid"):
                explain.class_occlusion(PixelClassifier(0, 0), image, ["a", "b"], grid=grid)
        with self.assertRaisesRegex(ValueError, "baseline"):
            explain.class_occlusion(PixelClassifier(0, 0), image, ["a", "b"], baseline="other")
        with (
            patch(
                "sys.argv", ["explain", "c", "i", "m", "out", "--grid", "3", "--baseline", "zero"]
            ),
            patch.object(explain, "explain") as run,
        ):
            explain.main()
        self.assertEqual(run.call_args.kwargs, {"grid": 3, "baseline": "zero"})
