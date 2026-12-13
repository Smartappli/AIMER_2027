"""Run the examples from the four drift guides on generated PNG files."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from PIL import Image

from benchmarks import drift_demo, drift_lab


class DriftDemoTests(unittest.TestCase):
    def test_browser_data_matches_synthetic_reports(self):
        source = drift_lab.OUTPUT.read_text(encoding="utf-8")
        self.assertEqual(source, drift_lab.render())
        data = json.loads(source.removeprefix("window.DRIFT_DATA = ").removesuffix(";\n"))
        self.assertEqual(tuple(data), drift_demo.SCENARIOS)
        self.assertEqual(data["missing"][0]["falseAlarm"], [0, None])
        self.assertEqual(data["weights"][0]["patients"], [2, 2])
        self.assertEqual(data["weights"][0]["cases"], [3, 3])
        self.assertNotIn("samples", data["swap"][0])
        self.assertEqual(data["swap"][1]["samples"][0], [[20, 40, 0, 1, 1], [20, 40, 2, 0, 0]])
        self.assertEqual(data["disjoint"][1]["samples"][1], [[40, 80, 1, 1, 2]])
        for row in data["replacement"][1:]:
            self.assertEqual(set(row), {"device", "status", "patients", "cases"})

    def test_browser_encoding_rejects_unrepresentable_pixels(self):
        for key in ("image", "mask", "prediction"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                manifest = drift_demo._manifest(Path(tmp) / "reference", "swap", False)
                case = json.loads(manifest.read_text(encoding="utf-8"))["cases"][0]
                path = manifest.parent / case[key]
                with Image.open(path) as source:
                    pixels = source.copy()
                pixels.putpixel((0, 15), 0)
                pixels.save(path)
                with self.assertRaises(ValueError):
                    drift_lab._sample(manifest.parent, case)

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
