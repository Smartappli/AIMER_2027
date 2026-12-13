"""Check the real policy functions against the two worked examples."""

import hashlib
import unittest

from PIL import Image

from benchmarks import practical_decisions as labs


class DecisionLabsTests(unittest.TestCase):
    def test_vote_count_changes_only_when_error_is_strictly_greater(self):
        data = labs.quorum()
        self.assertEqual(
            data["stations"],
            [
                {"name": "Changping", "observed": 3},
                {"name": "Gucheng", "observed": 6},
                {"name": "Dongsi", "observed": 9},
            ],
        )
        self.assertEqual(data["prediction"], 4)
        self.assertEqual(len(data["runs"]), 12)
        for run in data["runs"]:
            n = [3, 2, 1, 1, 1, 0][run["tolerance"]]
            self.assertCountEqual(run["voters"], ["Dongsi", "Gucheng", "Changping"][:n])
            self.assertEqual(run["decision"], "quarantine" if n >= run["quorum"] else "approved")

    def test_unlisted_term_blocks_the_whole_public_query(self):
        data = labs.topic()
        queries = {run["local"]: run["public"] for run in data["runs"]}
        self.assertEqual(len(queries), 16)
        for local, public in queries.items():
            self.assertEqual(public, "" if "ALPHA_17" in local else local)
        source = labs.DATA.parent / data["image"]
        with Image.open(source) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(
                hashlib.sha256(image.convert("L").tobytes()).hexdigest(),
                "868c3327e26eb8e1d20fbf07c85713e9e868eba962419877bdb454bfc3418403",
            )
