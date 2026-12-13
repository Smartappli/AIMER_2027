"""Guard the offline practicals against stale reports and broken commands."""

import io
import json
import unittest
from contextlib import redirect_stdout

from benchmarks import practicals


class PracticalTests(unittest.TestCase):
    def test_examples_are_reproducible_from_the_public_samples(self):
        source = practicals.OUTPUT.read_text(encoding="utf-8")
        self.assertEqual(source, practicals.render())
        examples = json.loads(source.removeprefix("window.EXAMPLES = ").removesuffix(";\n"))
        for name in practicals.EXAMPLES:
            with self.subTest(name=name), redirect_stdout(io.StringIO()) as output:
                practicals.main([name])
                self.assertEqual(json.loads(output.getvalue()), examples[name])
