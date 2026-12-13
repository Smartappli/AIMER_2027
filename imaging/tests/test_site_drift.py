import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np
from PIL import Image

from workshop_ml import image_drift
from workshop_ml.images import Source


class SiteDriftTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def manifest(self, name, rows):
        cases = []
        for i, (site, device, patient, pixels) in enumerate(rows):
            filename = f"private-{name}-{i}.png"
            Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / filename)
            case = {"patient": patient, "image": filename}
            if site is not None:
                case["site"] = site
            if device is not None:
                case["device"] = device
            cases.append(case)
        path = self.root / f"private-{name}.json"
        path.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        return path

    def run_cli(self, ref, cur, expected, *limits):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            try:
                image_drift.main([str(ref), str(cur), "--by-site-device", *limits])
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(code, expected, err.getvalue())
        self.assertNotRegex(err.getvalue(), "ward|scope|secret|private|Traceback")
        self.assertNotRegex(out.getvalue(), "secret|private")
        if expected == 2:
            self.assertEqual(out.getvalue(), "")
            return
        groups = json.loads(out.getvalue())["groups"]
        indexed = {(g["site"], g["device"]): g for g in groups}
        self.assertEqual(len(indexed), len(groups))
        return indexed

    def test_device_shifts_cancel_at_site_and_aliases_are_local_to_each_site(self):
        before = [
            ("ward1", "scope1", "secret-a", [0, 20]),
            ("ward1", "scope2", "b", [40, 60]),
            ("ward2", "scope1", "c", [5, 15]),
        ]
        after = [
            ("ward1", "scope1", "d", [60, 40]),
            ("ward1", "scope2", "e", [20, 0]),
            ("ward2", "scope1", "f", [8, 12]),
        ]
        ref, cur = self.manifest("ref", before), self.manifest("cur", after)
        self.assertEqual(image_drift.compare(ref, cur)["version"], 1)
        report = image_drift.compare_by_site(ref, cur)
        self.assertEqual(report["version"], 2)
        self.assertEqual(report["aggregation"], "mean_of_patient_means")
        self.manifest("ref", reversed(before))
        self.manifest("cur", reversed(after))
        self.assertEqual(image_drift.compare_by_site(ref, cur), report)
        groups = self.run_cli(ref, cur, 3, "--max-intensity-w1=0", "--max-contrast-w1=2")
        self.assertEqual(len(groups), 5)
        self.assertEqual(groups["ward1", None]["review"]["outside_limits"], [])
        for device, change in (("scope1", 40), ("scope2", -40)):
            group = groups["ward1", device]
            self.assertEqual(group["channels"]["gray"]["intensity"]["change"], change)
            self.assertEqual(group["review"]["outside_limits"], ["gray.intensity"])
        for device in (None, "scope1"):
            review = groups["ward2", device]["review"]
            self.assertEqual(review["outside_limits"], ["gray.contrast"])
        self.run_cli(ref, cur, 0, "--max-intensity-w1=40", "--max-contrast-w1=3")

    def test_site_weights_unique_patients_across_devices(self):
        before = [("a", "x", "p", [0]), ("a", "y", " p ", [20]), ("a", "x", "q", [90])]
        after = [("a", "x", "r", [1]), ("a", "y", "s", [21]), ("a", "x", "t", [91])]
        ref, cur = self.manifest("ref", before), self.manifest("cur", after)
        groups = self.run_cli(ref, cur, 3, "--min-patients=2")
        site = groups["a", None]
        self.assertEqual(site["reference"], {"cases": 3, "patients": 2})
        self.assertEqual(site["channels"]["gray"]["intensity"]["reference_mean"], 50)
        self.assertEqual(site["review"]["outside_limits"], [])
        self.assertEqual(groups["a", "x"]["review"]["outside_limits"], [])
        self.assertIn("reference.patients", groups["a", "y"]["review"]["outside_limits"])

    def test_retired_and_new_devices_remain_visible(self):
        ref = self.manifest("ref", [("ward", "scope1", "a", [1, 2])])
        cur = self.manifest("cur", [("ward", "scope2", "b", [2, 1])])
        groups = self.run_cli(ref, cur, 0)
        self.assertEqual(groups["ward", None]["status"], "compared")
        self.assertEqual(groups["ward", "scope1"]["status"], "reference_only")
        self.assertEqual(groups["ward", "scope2"]["status"], "current_only")
        for device in ("scope1", "scope2"):
            self.assertEqual(groups["ward", device]["channels"], {})
        self.run_cli(ref, cur, 3, "--max-intensity-w1=0")

    def test_mixed_site_layout_keeps_comparable_devices(self):
        ref = self.manifest("ref", [("a", "x", "p", [0]), ("a", "y", "q", [[1, 2, 3]])])
        cur = self.manifest("cur", [("a", "x", "r", [1]), ("a", "y", "s", [[2, 3, 4]])])
        groups = self.run_cli(ref, cur, 0)
        self.assertEqual(groups["a", None]["status"], "incompatible_layout")
        self.assertEqual(groups["a", None]["channels"], {})
        self.assertEqual(groups["a", "x"]["status"], "compared")
        self.assertEqual(set(groups["a", "y"]["channels"]), {"red", "green", "blue"})
        self.run_cli(ref, cur, 3, "--min-patients=1")

    def test_device_layout_changed_between_periods(self):
        ref = self.manifest("ref", [("a", "x", "p", [1])])
        cur = self.manifest("cur", [("a", "x", "q", [[1, 2, 3]])])
        groups = self.run_cli(ref, cur, 3, "--max-contrast-w1=0")
        for device in (None, "x"):
            self.assertEqual(groups["a", device]["status"], "incompatible_layout")
            self.assertEqual(groups["a", device]["channels"], {})

    def test_inconsistent_planes_are_invalid_even_when_group_layouts_can_differ(self):
        def read(z, x, y, width, height):
            return np.zeros((height, width), dtype=np.uint8 if z == 0 else np.uint16)

        with self.assertRaises(image_drift.ComparisonError):
            image_drift._measure(Source(3, 2, 2, read), None)

    def test_requires_safe_aliases_and_checks_overlap_across_sites(self):
        ref = self.manifest("ref", [("ward1", "scope1", "secret", [1])])
        for alias in (None, "", "secret/path", "secret name", 5, "a" * 81):
            for site, device in ((alias, "scope2"), ("ward2", alias)):
                with self.subTest(site=site, device=device):
                    cur = self.manifest("cur", [(site, device, "b", [2])])
                    self.run_cli(ref, cur, 2)
        for patient, pixels in ((" secret ", [2]), ("b", [1])):
            cur = self.manifest("cur", [("ward2", "scope2", patient, pixels)])
            self.run_cli(ref, cur, 2)
