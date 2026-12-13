"""Check tiled orientations against whole-array transformations."""

import unittest
from itertools import product

import numpy as np

from workshop_ml.images import Source
from workshop_ml.input_profile import _view_digest

# A quarter turn is a horizontal flip followed by transposition.
# Each pair gives (transpose, flip_x, flip_y) without and with a final mirror.
TURNS = (
    ((False, False, False), (False, True, False)),
    ((True, True, False), (True, True, True)),
    ((False, True, True), (False, False, True)),
    ((True, False, True), (True, False, False)),
)


class TiledViewTests(unittest.TestCase):
    def checked_digest(self, pixels, flags):
        planes, height, width = pixels.shape[:3]
        visited = np.zeros((planes, height, width), dtype=bool)

        def read(z, x, y, w, h):
            self.assertTrue(0 <= z < planes)
            self.assertTrue(0 <= x < x + w <= width and w <= 512)
            self.assertTrue(0 <= y < y + h <= height and h <= 512)
            region = np.s_[z, y : y + h, x : x + w]
            self.assertFalse(visited[region].any(), "Pixel read twice")
            visited[region] = True
            return pixels[region]

        digest = _view_digest(Source(width, height, planes, read), *flags)
        self.assertTrue(visited.all(), "Pixel omitted")
        return digest

    def test_tiled_symmetries_match_whole_array_on_both_planes(self):
        shapes = ((1, 1), (1, 512), (512, 1), (14, 513), (1025, 3), (517, 513))
        for (height, width), rgb in product(shapes, (False, True)):
            shape = (2, height, width, 3) if rgb else (2, height, width)
            pixels = np.arange(np.prod(shape)).reshape(shape).astype(">u2" if rgb else ">f4")
            if not rgb:
                pixels[0, 0, 0] = -0.0
            pixels.setflags(write=False)
            for turns, mirror in product(range(4), (False, True)):
                with self.subTest(shape=shape, turns=turns, mirror=mirror):
                    expected = np.rot90(pixels, turns, axes=(1, 2))
                    if mirror:
                        expected = np.flip(expected, axis=2)
                    # Compare with an already oriented, contiguous little-endian array.
                    reference = expected.astype(pixels.dtype.newbyteorder("<"), order="C")
                    if not rgb:
                        reference[reference == 0] = 0.0
                    self.assertEqual(
                        self.checked_digest(pixels, TURNS[turns][mirror]),
                        self.checked_digest(reference, (False, False, False)),
                    )

    def test_empty_grids_are_rejected_before_reading_any_region(self):
        for grid in ((0, 1, 1), (1, 0, 1), (1, 1, 0)):
            with self.subTest(grid=grid), self.assertRaisesRegex(ValueError, "non-empty"):
                _view_digest(Source(*grid, self.fail))
