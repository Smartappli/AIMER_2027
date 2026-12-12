import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from benchmarks import secure_aggregation as benchmark


class SecureAggregationBenchmarkTests(unittest.TestCase):
    def test_real_three_site_cases_match_integer_oracle_and_native_wire_profile(self):
        with patch.object(benchmark, "commit_id", return_value="fixture"):
            report = benchmark.evaluate()
        slots = report["protocol"]["parameters"]["slots"]
        self.assertRegex(report["runtime"]["helper_sha256"], r"^[0-9a-f]{64}$")
        scale = report["protocol"]["arithmetic"]["scale"]
        cases = report["cases"]
        self.assertEqual([c["coordinates"] for c in cases], [slots - 1, slots, slots + 1])
        self.assertEqual([c["chunks"] for c in cases], [1, 1, 2])
        self.assertEqual(
            [c["effective_weights"] for c in cases],
            [[1, 1, 1], [3, 1, 2], [1_000_000, 1_000_000, 1_000_000]],
        )
        for case in cases:
            self.assertEqual(case["verified_numerators"], case["coordinates"])
            self.assertEqual(
                case["max_abs_verified_numerator"], 32 * scale * sum(case["effective_weights"])
            )
            self.assertEqual(case["max_abs_mean_error_before_cast"], 0.5 / scale)
            self.assertEqual(
                set(case["phase_seconds"]),
                {"collective_key", "encrypt", "weighted_sum", "decryption_shares", "open"},
            )
            self.assertTrue(all(value >= 0 for value in case["phase_seconds"].values()))
        small, full, tail = [case["measured_bytes_per_stream"] for case in cases]
        self.assertEqual(small["ciphertext"], full["ciphertext"])
        self.assertEqual(tail["ciphertext"] - 8, 2 * (full["ciphertext"] - 8))
        self.assertEqual(tail["decryption_share"] - 8, 2 * (full["decryption_share"] - 8))

    def test_rejects_an_incorrect_opened_value_and_checks_mean_bound_separately(self):
        with tempfile.TemporaryDirectory() as folder:
            opened = Path(folder) / "sum"
            opened.write_bytes(struct.pack("<Qq", 1, 4))
            with self.assertRaisesRegex(ValueError, "numerator"):
                benchmark.verify_opened(opened, np.array([3]), np.array([6]), 1)
            with self.assertRaisesRegex(ValueError, "half a quantization step"):
                benchmark.verify_opened(opened, np.array([4]), np.array([6]), 1)
