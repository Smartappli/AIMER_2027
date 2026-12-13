"""Run the examples from the four drift guides on generated PNG files."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from benchmarks import drift_demo


class DriftDemoTests(unittest.TestCase):
    def test_preview_includes_the_observations_in_the_guides(self):
        expected = {
            "swap": [
                "S/* 50->50 10->10 0.5->0.5",
                "S/A 30->70 10->10 1->0",
                "S/B 70->30 10->10 0->1",
            ],
            "contrast": ["60->60 50->10 1->1"],
            "false-alarm": ["60->60 20->20 1->1 0->0 0->1"],
            "replacement": ["S/old reference_only", "S/new current_only"],
            "missing": ["60->60 20->20 1->1 0->0 0->null"],
            "weights": ["S/* 50->50", "S/A 45->45", "S/B 30->30"],
            "disjoint": ["0.6667->0 0->1"],
            "stable": ["60->60 20->20 1->1 0->0 0->0"],
        }
        self.assertCountEqual(expected, drift_demo.SCENARIOS)
        for scenario, observations in expected.items():
            with self.subTest(scenario=scenario):
                out = io.StringIO()
                with redirect_stdout(out):
                    drift_demo.main([scenario])
                preview = " ".join(out.getvalue().split())
                for observation in observations:
                    self.assertIn(observation, preview)

    def test_swap_review_limit_changes_the_exit_code_for_device_a_only(self):
        for limit in ("0", "1"):
            with self.subTest(limit=limit):
                out, err = io.StringIO(), io.StringIO()
                args = ["swap", "--json", "--max-dice-drop", limit]
                with redirect_stdout(out), redirect_stderr(err):
                    if limit == "0":
                        with self.assertRaises(SystemExit) as exc:
                            drift_demo.main(args)
                        self.assertEqual(exc.exception.code, 3)
                    else:
                        drift_demo.main(args)
                flagged = [
                    group["device"]
                    for group in json.loads(out.getvalue())["groups"]
                    if group["review"]["outside_limits"]
                ]
                self.assertEqual(flagged, ["A"] if limit == "0" else [])

    def test_limits_are_never_silently_ignored_in_preview(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            drift_demo.main(["swap", "--max-dice-drop", "0"])
        self.assertEqual(exc.exception.code, 2)
