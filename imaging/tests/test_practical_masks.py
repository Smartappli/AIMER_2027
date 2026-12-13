import hashlib
import unittest

import numpy as np
from PIL import Image

from benchmarks import practical_masks

# SHA-256 of the original archive members documented in practical_masks.
SHA256 = {
    "sky.jpg": "4d6527c6db8ef333982085cc2f1fd1a6b58ff7ed26e192a4b6208572f0b4c656",
    "sky-mask.png": "335fc9e8714f92ad4c17a343283932e552060e98bbe3a022b5eb7c40330bf466",
    "cracks.jpg": "c13ff914efe855ccd5e242807b33900ee44dd81eab68c15c9c4b7ab337cf102d",
    "cracks-mask.png": "892e25edaecfc6e951458163ca673c0a60725c1171664211e3d55b679122b570",
}


class PracticalMaskTests(unittest.TestCase):
    def test_examples_are_unmodified(self):
        for filename, digest in SHA256.items():
            with self.subTest(filename=filename):
                source = practical_masks.DATA / filename
                self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)

    def test_shift_moves_right_without_wrapping_or_changing_the_reference(self):
        pixels = np.array([[1, 0, 0, 1], [0, 1, 0, 0]], dtype=np.uint8)
        mask = Image.fromarray(pixels)
        shifted = practical_masks._shift(mask, 2)
        np.testing.assert_array_equal(shifted, [[0, 0, 1, 0], [0, 0, 0, 1]])
        np.testing.assert_array_equal(mask, pixels)

    def test_dice_at_each_native_offset_against_the_annotation(self):
        scores = practical_masks.build()
        self.assertEqual(set(scores), {"sky", "cracks"})
        for name, size in (("sky", (640, 480)), ("cracks", (224, 224))):
            with self.subTest(scene=name):
                with Image.open(practical_masks.DATA / f"{name}.jpg") as photo:
                    self.assertEqual(photo.size, size)
                with Image.open(practical_masks.DATA / f"{name}-mask.png") as mask:
                    self.assertEqual(mask.size, size)
                    truth = np.asarray(mask.convert("L")) > 0
                # Count the source columns that survive clipping, then their
                # intersection with the corresponding destination columns.
                expected = []
                for offset in range(9):
                    source = truth[:, : size[0] - offset]
                    hits = np.count_nonzero(source & truth[:, offset:])
                    area = np.count_nonzero(truth) + np.count_nonzero(source)
                    expected.append(round(2 * hits / area, 6))
                self.assertEqual(scores[name], expected)
                self.assertEqual(scores[name][0], 1.0)

        # The same displacement loses much more overlap on these thin cracks.
        self.assertEqual(practical_masks.BASELINE, 4)
        self.assertEqual(scores["sky"][4], 0.992548)
        self.assertEqual(scores["cracks"][4], 0.028349)
