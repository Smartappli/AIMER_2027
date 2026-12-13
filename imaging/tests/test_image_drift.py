import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image

from workshop_ml import image_drift
from workshop_ml.images import Source


class ImageDriftTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def manifest(self, name, rows):
        cases = []
        for i, (patient, pixels) in enumerate(rows):
            stem = f"private-{name}-{i}"
            if isinstance(pixels, np.ndarray):
                path = self.root / f"{stem}.nii"
                nib.save(nib.Nifti1Image(pixels, np.eye(4)), path)
            else:
                path = self.root / f"{stem}.png"
                Image.fromarray(np.array([pixels], dtype=np.uint8)).save(path)
            cases.append({"patient": patient, "image": path.name})
        manifest = self.root / f"private-{name}.json"
        manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")
        return manifest

    def test_equal_means_can_hide_drift_across_unequal_cohorts(self):
        before = [("a", [0]), (" a ", [4, 4]), ("b", [10])]
        after = [("c", [3]), ("d", [6]), ("e", [9])]
        ref = self.manifest("ref", before)
        cur = self.manifest("cur", after)
        report = image_drift.compare(ref, cur)
        self.assertEqual(report["version"], 1)
        self.assertEqual((report["format"], report["dtype"]), ("2d", "uint8"))
        self.assertEqual(report["aggregation"], "mean_of_patient_means")
        self.assertEqual(report["reference"], {"cases": 3, "patients": 2})
        self.assertEqual(report["current"], {"cases": 3, "patients": 3})
        intensity = report["channels"]["gray"]["intensity"]
        self.assertEqual((intensity["reference_mean"], intensity["current_mean"]), (6, 6))
        self.assertEqual(intensity["change"], 0)
        # Patient means [2, 10] and [3, 6, 9] give six equal-mass distances 1, 1, 4, 4, 1, 1.
        self.assertAlmostEqual(intensity["wasserstein"], 2)
        self.assertEqual(report["channels"]["gray"]["contrast"]["wasserstein"], 0)
        self.manifest("ref", reversed(before))
        self.manifest("cur", reversed(after))
        self.assertEqual(image_drift.compare(ref, cur), report)

    def test_contrast_loss_at_constant_intensity(self):
        ref = self.manifest("ref", [("a", [0, 100])])
        cur = self.manifest("cur", [("b", [40, 60])])
        gray = image_drift.compare(ref, cur)["channels"]["gray"]
        self.assertEqual(gray["intensity"]["wasserstein"], 0)
        self.assertEqual(
            gray["contrast"],
            {"reference_mean": 50, "current_mean": 10, "change": -40, "wasserstein": 40},
        )

    def test_green_channel_shift_is_isolated(self):
        ref = self.manifest("ref", [("a", [[1, 2, 3], [3, 2, 7]])])
        cur = self.manifest("cur", [("b", [[1, 12, 3], [3, 12, 7]])])
        channels = image_drift.compare(ref, cur)["channels"]
        self.assertEqual(set(channels), {"red", "green", "blue"})
        for name, metrics in channels.items():
            shift = 10 if name == "green" else 0
            self.assertEqual(metrics["intensity"]["change"], shift)
            self.assertEqual(metrics["intensity"]["wasserstein"], shift)
            self.assertEqual(metrics["contrast"]["wasserstein"], 0)

    def test_all_planes_and_partial_tiles_match_whole_volume_statistics(self):
        a = np.arange(513 * 2 * 3, dtype=np.float32).reshape(513, 2, 3) - 2000
        b = a * 2 + 300
        ref = self.manifest("ref", [("a", a)])
        cur = self.manifest("cur", [("b", b)])
        report = image_drift.compare(ref, cur)
        self.assertEqual((report["format"], report["dtype"]), ("volume", "float32"))
        for name, statistic in (("intensity", np.mean), ("contrast", np.std)):
            metrics = report["channels"]["gray"][name]
            old, new = statistic(a, dtype=np.float64), statistic(b, dtype=np.float64)
            self.assertAlmostEqual(metrics["reference_mean"], old)
            self.assertAlmostEqual(metrics["current_mean"], new)
            self.assertAlmostEqual(metrics["change"], new - old)
            self.assertAlmostEqual(metrics["wasserstein"], abs(new - old))

    def test_rejects_patient_overlap_missing_pseudonyms_and_duplicate_files(self):
        ref = self.manifest("ref", [("a", [7])])
        for reason, rows in (
            ("shared patient", [(" a ", [8])]),
            ("blank patient", [("  ", [8])]),
            ("missing patient", [(None, [8])]),
            ("copy across periods", [("b", [7])]),
            ("copy within period", [("b", [8]), ("c", [8])]),
        ):
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                image_drift.compare(ref, self.manifest("cur", rows))

    def test_rejects_incompatible_or_nonfinite_images(self):
        volume = np.zeros((2, 2, 2), dtype=np.uint8)
        for reason, before, after in (
            ("channels", [1], [[1, 2, 3]]),
            ("format", [1], volume),
            ("dtype", volume, volume.astype(np.int16)),
            ("nonfinite", volume.astype(np.float32), np.full(volume.shape, np.nan, np.float32)),
        ):
            ref = self.manifest("ref", [("a", before)])
            cur = self.manifest("cur", [("b", after)])
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                image_drift.compare(ref, cur)

    def test_reader_must_supply_a_nonempty_grid_and_complete_tiles(self):
        for width, tile in ((0, None), (3, np.ones((1, 2))), (3, np.ones((1, 3, 4)))):
            image = Source(width, 1, 1, lambda *args, pixels=tile: pixels)
            with self.subTest(width=width, shape=np.shape(tile)), self.assertRaises(ValueError):
                image_drift._measure(image, None)

    def test_unreadable_manifest_has_a_fixed_diagnostic(self):
        ref = self.manifest("ref", [("secret-a", [1])])
        cur = self.root / "private-invalid.json"
        cur.write_text("invalid secret", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_:
            image_drift.main([str(ref), str(cur)])
        self.assertEqual(exit_.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Cannot compare cohorts", err.getvalue())
        self.assertNotRegex(err.getvalue(), "private|secret|Traceback")

    def test_cli_keeps_patient_names_and_paths_out_of_both_streams(self):
        ref = self.manifest("ref", [("secret-a", [1])])
        cur = self.manifest("cur", [("secret-b", [2])])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            image_drift.main([str(ref), str(cur)])
        self.assertEqual(json.loads(out.getvalue()), image_drift.compare(ref, cur))
        self.assertEqual(err.getvalue(), "")
        self.assertNotRegex(out.getvalue(), "private|secret")

        (self.root / "private-cur-0.png").unlink()
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_:
            image_drift.main([str(ref), str(cur)])
        self.assertEqual(exit_.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertTrue(err.getvalue())
        self.assertNotRegex(err.getvalue(), "private|secret|Traceback")
