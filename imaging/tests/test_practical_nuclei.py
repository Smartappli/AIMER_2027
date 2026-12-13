"""Verify the public BBBC039 field and the six simulated detection reports offline."""

import hashlib
import unittest

from PIL import Image

from benchmarks import practical_nuclei


class PracticalNucleiTests(unittest.TestCase):
    def test_original_mask_and_windowed_field_are_aligned(self):
        labels = practical_nuclei.DATA / "labels.png"
        self.assertEqual(
            hashlib.sha256(labels.read_bytes()).hexdigest(),
            "2b16337f4dd83d1a8801df0e876dc8f45ad156d6691e70a0963ea422ea4bb14c",
        )
        with Image.open(labels) as mask, Image.open(practical_nuclei.DATA / "nuclei.png") as field:
            self.assertEqual(field.mode, "L")
            self.assertEqual(field.size, (696, 520))
            self.assertEqual(mask.size, field.size)
            self.assertEqual(
                hashlib.sha256(field.tobytes()).hexdigest(),
                "aa3b529b90326f421ee8fd1f479ed4148781d734ea5a03e1a5aac61fb0fccd64",
            )
            artifact = practical_nuclei.build()["artifact"]
            self.assertIsNone(mask.convert("RGB").crop(artifact).getbbox())
            self.assertLess(field.crop(artifact).getextrema()[1], 10)

    def test_different_input_cannot_replace_the_preview(self):
        with self.assertRaisesRegex(ValueError, "P23_s7"):
            practical_nuclei.prepare_preview(practical_nuclei.DATA / "labels.png")

    def test_separate_touching_nuclei_and_keep_partial_ones_at_the_top(self):
        sample = practical_nuclei.build()
        self.assertEqual(
            sample["boxes"],
            [
                [195, 0, 220, 17],
                [224, 0, 240, 15],
                [431, 60, 457, 102],
                [330, 76, 344, 101],
                [156, 184, 188, 202],
                [406, 210, 427, 229],
                [417, 225, 432, 240],
                [10, 252, 40, 276],
                [360, 305, 380, 327],
                [309, 350, 331, 373],
                [89, 482, 107, 506],
                [77, 490, 92, 513],
            ],
        )
        self.assertEqual(sample["scores"], [0.95] * 11 + [0.45])

    def test_equal_counts_can_hide_a_miss_and_a_false_positive(self):
        keys = ("threshold", "remove", "count", "tp", "fp", "fn")
        runs = practical_nuclei.build()["runs"]
        self.assertEqual(
            [tuple(run[key] for key in keys) for run in runs],
            [
                (0.4, False, 13, 12, 1, 0),
                (0.4, True, 12, 12, 0, 0),
                (0.6, False, 12, 11, 1, 1),
                (0.6, True, 11, 11, 0, 1),
                (0.8, False, 11, 11, 0, 1),
                (0.8, True, 11, 11, 0, 1),
            ],
        )
