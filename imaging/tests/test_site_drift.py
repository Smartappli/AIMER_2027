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

    def labelled(self, name, rows):
        path = self.manifest(name, [row[:4] for row in rows])
        record = json.loads(path.read_bytes())
        record.update(checkpoint_sha256="a" * 64, protocol_sha256="b" * 64)
        for i, (case, row) in enumerate(zip(record["cases"], rows, strict=True)):
            for kind, pixels in zip(("mask", "prediction"), row[4:], strict=True):
                case[kind] = f"private-{name}-{i}-{kind}.png"
                Image.fromarray(np.array([pixels], dtype=np.uint8)).save(self.root / case[kind])
        path.write_text(json.dumps(record), encoding="utf-8")
        return path

    def test_device_losses_can_cancel_in_the_site_performance_report(self):
        positive, negative = [1, 0], [0, 0]
        ref = self.labelled(
            "ref",
            [
                ("ward", "x", "a", [10, 20], positive, positive),
                ("ward", "x", "a", [11, 21], negative, negative),
                ("ward", "y", "b", [50, 60], positive, negative),
                ("ward", "y", "b", [51, 61], negative, positive),
            ],
        )
        cur = self.labelled(
            "cur",
            [
                ("ward", "x", "c", [60, 50], positive, negative),
                ("ward", "x", "c", [61, 51], negative, positive),
                ("ward", "y", "d", [20, 10], positive, positive),
                ("ward", "y", "d", [21, 11], negative, negative),
            ],
        )
        self.assertNotIn("performance", self.run_cli(ref, cur, 0)["ward", None])
        options = [
            "--with-segmentation",
            "--max-dice-drop=0",
            "--max-fp-rise=0",
            "--max-no-overlap-rise=0",
            "--max-intensity-w1=40",
        ]
        groups = self.run_cli(ref, cur, 3, *options)
        self.assertNotIn("a" * 64, json.dumps(list(groups.values())))
        site = groups["ward", None]
        self.assertTrue(all(m["change"] == 0 for m in site["performance"].values()))
        self.assertEqual(site["review"]["outside_limits"], [])
        failing = groups["ward", "x"]
        self.assertEqual(failing["channels"]["gray"]["intensity"]["change"], 40)
        self.assertEqual(failing["performance"]["dice_on_positive_cases"]["change"], -1)
        self.assertEqual(
            failing["performance"]["false_positive_fraction_on_negative_cases"]["change"], 1
        )
        self.assertCountEqual(failing["review"]["outside_limits"], failing["performance"].keys())
        self.assertEqual(groups["ward", "y"]["review"]["outside_limits"], [])
        self.run_cli(ref, cur, 0, "--with-segmentation", "--max-dice-drop=1", "--max-fp-rise=1")

    def test_unevaluable_metric_triggers_review_only_when_requested(self):
        ref = self.labelled("ref", [("ward", "x", "a", [1], [1], [1])])
        cur = self.labelled("cur", [("ward", "x", "b", [2], [1], [1])])
        groups = self.run_cli(ref, cur, 0, "--with-segmentation", "--max-dice-drop=0")
        fp = "false_positive_fraction_on_negative_cases"
        self.assertIsNone(groups["ward", "x"]["performance"][fp]["change"])
        groups = self.run_cli(ref, cur, 3, "--with-segmentation", "--max-fp-rise=1")
        self.assertIn(fp + ".unavailable", groups["ward", "x"]["review"]["outside_limits"])
        groups = self.run_cli(ref, cur, 3, "--with-segmentation", "--min-patients=1")
        self.assertIn("current.negative_patients", groups["ward", None]["review"]["outside_limits"])

    def test_missing_positives_do_not_invalidate_the_observed_false_alarm_rate(self):
        ref = self.labelled("ref", [("ward", "x", "a", [1], [0], [1])])
        cur = self.labelled("cur", [("ward", "x", "b", [2], [0], [0])])
        groups = self.run_cli(ref, cur, 3, "--with-segmentation", "--min-patients=1")
        for group in groups.values():
            self.assertEqual(
                group["review"]["outside_limits"],
                ["reference.positive_patients", "current.positive_patients"],
            )
            metrics = group["performance"]
            self.assertEqual(metrics["false_positive_fraction_on_negative_cases"]["change"], -1)
            self.assertIsNone(metrics["dice_on_positive_cases"]["change"])

    def test_segmentation_rejects_missing_or_malformed_reference_digests(self):
        ref = self.labelled("ref", [("ward", "x", "a", [1], [1], [1])])
        cur = self.labelled("cur", [("ward", "x", "b", [2], [1], [1])])
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            image_drift.main([str(ref), str(cur), "--with-segmentation"])
        self.assertEqual(exc.exception.code, 2)
        original = ref.read_bytes()
        for value in (None, "z" * 64, "a" * 63):
            with self.subTest(value=value):
                record = json.loads(original)
                record["checkpoint_sha256"] = value
                ref.write_text(json.dumps(record), encoding="utf-8")
                self.run_cli(ref, cur, 2, "--with-segmentation")

    def test_segmentation_requires_a_fixed_declared_protocol_and_complete_pairs(self):
        ref = self.labelled("ref", [("ward", "x", "a", [1], [1], [1])])
        cur = self.labelled("cur", [("ward", "x", "b", [2], [1], [1])])
        self.run_cli(ref, cur, 2, "--max-dice-drop=0.1")
        for flag in ("--max-dice-drop=-1", "--max-fp-rise=1.1", "--max-no-overlap-rise=nan"):
            self.run_cli(ref, cur, 2, "--with-segmentation", flag)
        original = cur.read_bytes()
        for field in ("checkpoint_sha256", "protocol_sha256", "mask", "prediction"):
            with self.subTest(field=field):
                record = json.loads(original)
                if field in record:
                    record[field] = "c" * 64
                else:
                    del record["cases"][0][field]
                cur.write_text(json.dumps(record), encoding="utf-8")
                self.run_cli(ref, cur, 2, "--with-segmentation")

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
