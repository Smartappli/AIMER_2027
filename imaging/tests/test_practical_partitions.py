"""Reproduce the two offline exercises from their public source extracts."""

import unittest

from benchmarks import practical_partitions


class PracticalPartitionTests(unittest.TestCase):
    def test_swatch_order_and_rounded_rgb_means(self):
        sample = practical_partitions.build()["coverage"]
        self.assertEqual(
            sample["classes"], ["brickface", "sky", "foliage", "cement", "window", "path", "grass"]
        )
        # The UCI source stores blue before green.
        self.assertEqual(
            sample["rgb"],
            [
                [7, 4, 8],
                [118, 124, 142],
                [1, 3, 6],
                [36, 35, 48],
                [0, 0, 0],
                [56, 56, 78],
                [17, 28, 25],
            ],
        )

    def test_complete_labels_can_leave_a_class_unrepresented(self):
        runs = practical_partitions.build()["coverage"]["runs"]
        self.assertEqual(len(runs), 4)
        self.assertEqual(
            {
                (r["restored"], r["added"]): (r["images"], r["annotated"], r["status"], r["counts"])
                for r in runs
            },
            {
                (False, False): (6, 5, "partial", [1, 1, 1, 1, 0, 1, 0]),
                (False, True): (7, 6, "partial", [1, 1, 1, 1, 0, 1, 1]),
                (True, False): (6, 6, "ready", [1, 1, 1, 1, 1, 1, 0]),
                (True, True): (7, 7, "ready", [1, 1, 1, 1, 1, 1, 1]),
            },
        )

    def test_real_island_sizes_and_every_simulated_absence(self):
        sample = practical_partitions.build()["federated"]
        self.assertEqual(sample["sites"], ["Biscoe", "Dream", "Torgersen"])
        self.assertEqual(sample["sizes"], [168, 124, 52])
        self.assertEqual(
            sample["runs"],
            [
                {"absent": None, "raw": [168, 124, 52], "capped": [168, 124, 52]},
                {"absent": "Biscoe", "raw": [0, 124, 52], "capped": [0, 52, 52]},
                {"absent": "Dream", "raw": [168, 0, 52], "capped": [52, 0, 52]},
                {"absent": "Torgersen", "raw": [168, 124, 0], "capped": [124, 124, 0]},
            ],
        )
