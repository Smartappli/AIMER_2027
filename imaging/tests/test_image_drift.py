import io
import json
import logging
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from itertools import product
from pathlib import Path
from unittest.mock import patch

import nibabel as nib
import numpy as np
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage

from workshop_ml import image_drift, input_profile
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

    def invoke(self, ref, cur, *options):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            try:
                image_drift.main([str(ref), str(cur), *options])
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_limit_combinations_preserve_measurements_and_count_patients_once(self):
        ref = self.manifest("ref", [("a", [0, 100]), ("b", [100, 0])])
        cur = self.manifest("cur", [("c", [50, 70]), ("c", [70, 50])])
        baseline = image_drift.compare(ref, cur)
        for size, intensity, contrast in product((None, 2), (None, 10, 0), (None, 40, 39)):
            with self.subTest(size=size, intensity=intensity, contrast=contrast):
                limits = {}
                expected = []
                if size is not None:
                    limits["min_patients"] = size
                    expected.append("current.patients")
                if intensity is not None:
                    limits["max_intensity_w1"] = intensity
                    if intensity == 0:
                        expected.append("gray.intensity")
                if contrast is not None:
                    limits["max_contrast_w1"] = contrast
                    if contrast == 39:
                        expected.append("gray.contrast")
                flags = [f"--{name.replace('_', '-')}={value}" for name, value in limits.items()]
                code, out, err = self.invoke(ref, cur, *flags)
                self.assertEqual(code, 3 if expected else 0)
                report = json.loads(out)
                if limits:
                    self.assertEqual(
                        report.pop("review"), {"limits": limits, "outside_limits": expected}
                    )
                self.assertEqual(report, baseline)
                self.assertEqual(bool(err), bool(expected))
                for issue in expected:
                    self.assertIn(issue, err)

    def test_inclusive_limit_handles_roundoff_for_unequal_cohorts(self):
        ref = self.manifest("ref", [("a", [0]), ("b", [2])])
        cur = self.manifest("cur", [("c", [1]), ("d", [3]), ("e", [8])])
        # Six equal masses move by 1, 1, 3, 1, 6, 6. The exact mean is 3.
        for limit, expected in (("3", 0), ("2.999999999999", 3)):
            with self.subTest(limit=limit):
                code, out, _ = self.invoke(ref, cur, "--max-intensity-w1", limit)
                self.assertEqual(code, expected)
                metric = json.loads(out)["channels"]["gray"]["intensity"]
                self.assertAlmostEqual(metric["wasserstein"], 3.0)

    def test_zero_limit_still_detects_a_tiny_nonzero_distance(self):
        ref = self.manifest("ref", [("a", np.zeros((1, 1, 1)))])
        cur = self.manifest("cur", [("b", np.full((1, 1, 1), 1e-19))])
        code, out, _ = self.invoke(ref, cur, "--max-intensity-w1", "0")
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(out)["review"]["outside_limits"], ["gray.intensity"])

    def test_subprocess_stops_on_a_single_channel_and_small_reference(self):
        ref = self.manifest("ref", [("secret-a", [[1, 2, 3]])])
        cur = self.manifest("cur", [("secret-b", [[1, 12, 3]]), ("secret-c", [[1, 14, 3]])])
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "workshop_ml.image_drift",
                str(ref),
                str(cur),
                "--max-intensity-w1",
                "10",
                "--min-patients",
                "2",
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 3, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(
            report["review"]["outside_limits"], ["reference.patients", "green.intensity"]
        )
        self.assertNotRegex(result.stderr + result.stdout, "private|secret|Traceback")

    def test_invalid_limits_are_usage_errors_without_output(self):
        ref = self.manifest("ref", [("a", [1])])
        cur = self.manifest("cur", [("b", [2])])
        for option in (
            "--min-patients=0",
            "--min-patients=1.5",
            "--min-patients=private-value",
            "unexpected-private-file.json",
            "--max-intensity-w1=-1",
            "--max-contrast-w1=inf",
            "--max-intensity-w1=nan",
        ):
            with self.subTest(option=option):
                code, out, err = self.invoke(ref, cur, option)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertNotRegex(err, "private|Traceback")

    def dicom(self, index, pixels, slope=None):
        path = self.root / f"private-{index}.DCM"
        meta = FileMetaDataset()
        meta.TransferSyntaxUID = ExplicitVRLittleEndian
        meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
        meta.MediaStorageSOPInstanceUID = f"2.25.{index}"
        ds = FileDataset(str(path), {}, file_meta=meta, preamble=bytes(128))
        ds.SpecificCharacterSet = "ISO_IR 100"
        ds.PatientName = "synthetic"
        ds.Rows = ds.SamplesPerPixel = 1
        ds.Columns = len(pixels)
        ds.PhotometricInterpretation = "MONOCHROME2"
        ds.BitsStored = ds.BitsAllocated = 8
        ds.HighBit = 7
        ds.PixelRepresentation = 0
        ds.PixelData = bytes(pixels)
        if slope is not None:
            ds.RescaleSlope = slope
            ds.RescaleIntercept = -10
        ds.save_as(path, enforce_file_format=True)
        manifest = self.root / f"dicom-{index}.json"
        case = {"patient": f"synthetic-{index}", "image": path.name}
        manifest.write_text(json.dumps({"cases": [case]}), encoding="utf-8")
        return manifest, path

    def test_dicom_and_png_are_not_interchangeable_at_equal_bit_depth(self):
        ref, _ = self.dicom(1, [1, 2])
        cur = self.manifest("cur", [("b", [2, 3])])
        with self.assertRaisesRegex(image_drift.ComparisonError, "format"):
            image_drift.compare(ref, cur)

    def test_dicom_compares_rescaled_values_without_changing_the_catalogue_profile(self):
        ref, _ = self.dicom(1, [2, 4], slope=2)
        cur, _ = self.dicom(2, [4, 8], slope=1)
        report = image_drift.compare(ref, cur)
        self.assertEqual(report["format"], "dicom")
        gray = report["channels"]["gray"]
        self.assertEqual(gray["intensity"]["reference_mean"], -4)
        self.assertEqual(gray["intensity"]["wasserstein"], 0)
        self.assertEqual(gray["contrast"]["reference_mean"], 2)
        self.assertEqual(gray["contrast"]["wasserstein"], 0)
        self.assertEqual(input_profile.inspect(ref)["formats"]["2d"], 1)

    def test_dicom_warning_cannot_echo_tags_in_logs_or_cli_output(self):
        ref, path = self.dicom(1, [1, 2])
        original = path.read_bytes()
        self.assertIn(b"ISO_IR 100", original)
        path.write_bytes(original.replace(b"ISO_IR 100", b"secret-000"))
        cur = self.manifest("cur", [("b", [2])])
        with self.assertNoLogs("pydicom", level="WARNING"):
            code, out, err = self.invoke(ref, cur)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("reader reported a warning", err)
        self.assertNotRegex(err, "secret|private|Traceback")

    def test_reader_log_without_warning_stops_comparison_and_restores_filters(self):
        logger = logging.getLogger("nibabel.global")
        previous = logger.filters.copy()

        def noisy_reader(*args):
            logger.warning("private location")
            return {}

        with (
            patch.object(image_drift, "compare", noisy_reader),
            self.assertNoLogs("nibabel.global"),
        ):
            code, out, err = self.invoke("a", "b")
        self.assertEqual(logger.filters, previous)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("reader reported a warning", err)
        self.assertNotIn("private", err)

    def test_unreadable_manifest_has_a_fixed_diagnostic(self):
        ref = self.manifest("ref", [("secret-a", [1])])
        cur = self.root / "private-invalid.json"
        cur.write_text("invalid secret", encoding="utf-8")
        code, out, err = self.invoke(ref, cur, "--min-patients=2")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Cannot compare cohorts", err)
        self.assertNotRegex(err, "private|secret|Traceback")

    def test_cli_keeps_patient_names_and_paths_out_of_both_streams(self):
        ref = self.manifest("ref", [("secret-a", [1])])
        cur = self.manifest("cur", [("secret-b", [2])])
        code, out, err = self.invoke(ref, cur)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), image_drift.compare(ref, cur))
        self.assertEqual(err, "")
        self.assertNotRegex(out, "private|secret")

        (self.root / "private-cur-0.png").unlink()
        code, out, err = self.invoke(ref, cur)
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err)
        self.assertNotRegex(err, "private|secret|Traceback")
