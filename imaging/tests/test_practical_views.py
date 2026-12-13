"""Check the two public samples and the results presented by labs 9 and 10."""

import hashlib
import unittest

import numpy as np
from PIL import Image

from benchmarks import practical_views


class PracticalViewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = practical_views.build()

    def test_public_inputs_are_unchanged(self):
        for name, digest in (
            ("cells.npz", "23ca637052d8037f78469cab21dacc7ba9bea8c58e312db764793b942399b63c"),
            ("tiles.jpg", "e22ddbc8d7cd4490982b331898ce3140e0159066bf68d635e81f01899df514bc"),
        ):
            with self.subTest(name=name):
                contents = (practical_views.DATA / name).read_bytes()
                self.assertEqual(hashlib.sha256(contents).hexdigest(), digest)
        with self.assertRaisesRegex(ValueError, "cells3d"):
            practical_views.prepare_planes(practical_views.DATA / "tiles.jpg")

    def test_three_depths_share_one_window_and_keep_their_orientation(self):
        sample = self.examples["planes"]
        self.assertEqual((sample["width"], sample["height"], sample["threshold"]), (256, 256, 128))
        runs = sample["runs"]
        self.assertEqual([run["z"] for run in runs], [22, 34, 46])
        self.assertEqual([run["bright"] for run in runs], [7057, 21734, 8547])
        with np.load(practical_views.DATA / "cells.npz") as archive:
            planes = archive["planes"]
        self.assertEqual(planes.shape, (3, 256, 256))
        self.assertEqual(planes.dtype, np.uint16)
        exports = practical_views._exports()
        for i, run in enumerate(runs):
            with self.subTest(plane=i):
                self.assertEqual(run["plane"], i)
                with Image.open(practical_views.DATA.parent / run["file"]) as preview:
                    displayed = np.asarray(preview)
                expected = np.rint(np.interp(planes[i], [3000, 21000], [0, 255]))
                np.testing.assert_array_equal(displayed, expected)
                np.testing.assert_array_equal(displayed, exports[i])
                self.assertEqual(run["bright"], np.count_nonzero(displayed >= 128))

    def test_first_complete_tile_and_cost_of_more_overlap(self):
        sample = self.examples["tiles"]
        self.assertEqual(sample["size"], 704)
        self.assertEqual(sample["target"], [608, 272, 832, 512])
        with Image.open(practical_views.DATA.parent / sample["file"]) as image:
            self.assertEqual(image.size, (sample["width"], sample["height"]))
            self.assertEqual(image.size, (1280, 816))
        runs = sample["runs"]
        self.assertEqual([run["overlap"] for run in runs], [0, 48, 96, 144, 192])
        self.assertEqual([len(run["boxes"]) for run in runs], [4, 4, 4, 6, 6])
        self.assertEqual([run["covering"] for run in runs], [[], [], [1], [1], [1]])
        # At 96 px overlap the second tile starts exactly at the target's left edge.
        self.assertEqual(runs[2]["boxes"][1], [608, 0, 1280, 704])
        for run in runs:
            with self.subTest(overlap=run["overlap"]):
                covered = np.zeros((816, 1280), dtype=bool)
                complete = []
                for i, (x1, y1, x2, y2) in enumerate(run["boxes"]):
                    self.assertTrue(0 <= x1 < x2 <= 1280 and 0 <= y1 < y2 <= 816)
                    covered[y1:y2, x1:x2] = True
                    if x1 <= 608 and x2 >= 832 and y1 <= 272 and y2 >= 512:
                        complete.append(i)
                self.assertTrue(covered.all())
                self.assertEqual(run["covering"], complete)
