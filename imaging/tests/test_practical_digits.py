import hashlib
import unittest

from benchmarks import practical_digits


class PracticalDigitsTests(unittest.TestCase):
    def test_browser_values_reproduce_both_uci_rows(self):
        result = practical_digits.build()
        self.assertEqual(result["label"], 3)
        rows = []
        for key in ("train", "test"):
            pixels = result[key]
            self.assertEqual(len(pixels), 64)
            self.assertTrue(all(type(value) is int and 0 <= value <= 16 for value in pixels))
            rows.append(",".join(map(str, [*pixels, result["label"]])))
        # SHA-256 of the two source lines, with LF endings on every platform.
        self.assertEqual(
            hashlib.sha256(("\n".join(rows) + "\n").encode("ascii")).hexdigest(),
            "a287fbeb3662e5002624cbfeddbeed16b435ff4e9d7461383818a39414a4a20e",
        )

    def test_reencoding_and_reflection_need_different_overlap_checks(self):
        self.assertEqual(
            practical_digits.build()["runs"],
            [
                {"kind": "copy", "files": 1, "pixels": 1, "orientations": 1},
                {"kind": "recode", "files": 0, "pixels": 1, "orientations": 1},
                {"kind": "mirror", "files": 0, "pixels": 0, "orientations": 1},
                {"kind": "fresh", "files": 0, "pixels": 0, "orientations": 0},
            ],
        )
