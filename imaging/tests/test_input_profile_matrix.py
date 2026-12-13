"""Regression matrix for all valid combinations of partition checks."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from workshop_ml import input_profile, profile_summary

PARTS = ("train", "validation", "test")
PAIRS = ("train_validation", "train_test", "validation_test")
NONE = (0, 0, 0)
TV = (1, 0, 0)
TT = (0, 1, 0)
VT = (0, 0, 1)
ALL = (1, 1, 1)

# Hand-labelled intersections, independent of pixel digests and of the CLI.
# Each character is one image. Rows give train, validation and test in that order.
# Expected counts are for patient pseudonyms, files, pixels and orientation groups.
SCENARIOS = (
    ("disjoint", ("A", "B", "C"), ("x", "y", "z"), NONE, NONE, NONE, NONE),
    ("patient", ("A", "B", "C"), ("x", " x ", "z"), TV, NONE, NONE, NONE),
    ("missing", ("A", "B", "C"), ("x", " ", "z"), NONE, NONE, NONE, NONE),
    ("renamed", ("C", "A", "D"), ("x", "y", "z"), NONE, VT, VT, VT),
    ("metadata", ("A", "B", "E"), ("x", "y", "z"), NONE, NONE, TT, TT),
    ("rotated", ("A", "R", "C"), ("x", "y", "z"), NONE, NONE, NONE, TV),
    ("reflected", ("C", "A", "M"), ("x", "y", "z"), NONE, NONE, NONE, VT),
    ("one pixel", ("A", "P", "B"), ("x", "y", "z"), NONE, NONE, NONE, NONE),
    ("duplicates", ("AA", "D", "AD"), ("x", "x", "x"), ALL, ALL, ALL, ALL),
    ("mixed", ("AM", "MA", "R"), (None, "z", "z"), VT, (2, 0, 0), (2, 0, 0), ALL),
)


class PartitionMatrixTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        a = np.arange(35, dtype=np.uint8).reshape(5, 7)
        changed = np.rot90(a).copy()
        changed[-1, -1] ^= 1
        for key, pixels in {
            "A": a,
            "B": a + 50,
            "C": a + 100,
            "R": np.rot90(a),
            "M": np.fliplr(a),
            "P": changed,
        }.items():
            Image.fromarray(pixels).save(self.root / f"{key}.png")
        (self.root / "D.png").write_bytes((self.root / "A.png").read_bytes())
        metadata = PngInfo()
        metadata.add_text("Comment", "synthetic metadata")
        Image.fromarray(a).save(self.root / "E.png", pnginfo=metadata)

    def manifests(self, partitions, patients):
        args = []
        for part, images, patient in zip(PARTS, partitions, patients, strict=True):
            manifest = self.root / f"{part}.json"
            cases = [{"image": f"{key}.png", "patient": patient} for key in images]
            manifest.write_text(json.dumps({"cases": cases}), encoding="utf-8")
            if part != "train":
                args.append(f"--{part}-manifest")
            args.append(str(manifest))
        return args

    def invoke(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = 0
            try:
                input_profile.main(args)
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_partition_decisions_and_report_separation(self):
        for name, partitions, patients, ids, files, pixels, groups in SCENARIOS:
            args = self.manifests(partitions, patients)
            missing = [
                part for part, value in zip(PARTS, patients) if not value or not value.strip()
            ]
            for compare, mode, stop, require in product(
                (False, True), range(3), (False, True), (False, True)
            ):
                with self.subTest(case=name, files=compare, mode=mode, stop=stop, require=require):
                    local = self.root / f"{name}-{compare}-{mode}-{stop}-{require}.json"
                    options = []
                    public = {"overlaps": dict(zip(PAIRS, ids))}
                    private = {}
                    if compare:
                        options.append("--compare-files")
                        public["file_overlaps"] = dict(zip(PAIRS, files))
                    if mode:
                        options.extend(["--compare-pixels", str(local)])
                        private["pixel_overlaps"] = dict(zip(PAIRS, pixels))
                    if mode == 2:
                        options.append("--compare-orientations")
                        private["orientation_overlaps"] = dict(zip(PAIRS, groups))
                    if stop:
                        options.append("--fail-on-overlap")
                    if require:
                        options.append("--require-pseudonyms")

                    messages = [
                        f"Partition overlap in {pair} ({field})."
                        for field, counts in (public | private).items()
                        for pair, count in counts.items()
                        if stop and count
                    ]
                    if require:
                        messages.extend(
                            f"Missing patient pseudonyms in {part}." for part in missing
                        )
                    code, out, err = self.invoke(args + options)
                    self.assertEqual(code, 3 if messages else 0)
                    self.assertCountEqual(err.splitlines(), messages)
                    profile = profile_summary.decode(out)
                    self.assertEqual(profile["version"], 3 if compare else 2)
                    for key, counts in public.items():
                        self.assertEqual(profile[key], counts)
                    self.assertEqual(local.exists(), bool(mode))
                    if mode:
                        self.assertEqual(
                            json.loads(local.read_bytes()), {"version": mode, **private}
                        )

    def test_reordering_cases_and_flags_preserves_both_reports_and_diagnostics(self):
        def run(rows, name, reverse_flags=False):
            args = self.manifests(rows, (None, "z", "z"))
            if reverse_flags:
                args = args[:1] + args[3:] + args[1:3]
            local = self.root / name
            result = self.invoke(
                [
                    *args,
                    "--compare-files",
                    "--compare-pixels",
                    str(local),
                    "--compare-orientations",
                    "--fail-on-overlap",
                    "--require-pseudonyms",
                ]
            )
            self.assertEqual(result[0], 3)
            return result, local.read_bytes()

        baseline = run(("AM", "MB", "RB"), "first.json")
        self.assertEqual(baseline, run(("AM", "MB", "RB"), "repeat.json"))
        self.assertEqual(baseline, run(("MA", "BM", "BR"), "reordered.json", True))

    def test_command_exit_and_profile_with_boxes_on_image_boundaries(self):
        args = self.manifests(("A", "B", "D"), ("x", "y", "z"))
        boxes = [[0, 0, 0, 7, 5], [1, 6, 4, 7, 5]]
        case = {"image": "A.png", "patient": "synthetic-id", "planes": [boxes]}
        Path(args[0]).write_text(json.dumps({"cases": [case]}), encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "workshop_ml.input_profile",
                *args,
                "--compare-files",
                "--fail-on-overlap",
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(result.stderr.strip(), "Partition overlap in train_test (file_overlaps).")
        self.assertNotIn("synthetic-id", result.stdout)
        profile = profile_summary.decode(result.stdout)
        self.assertEqual(profile["annotations"]["instances"], 1)
        self.assertEqual(profile["file_overlaps"], dict(zip(PAIRS, TT)))

    def test_invalid_inputs_never_publish_a_partial_profile_or_reuse_a_report(self):
        args = self.manifests(("A", "B", "A"), ("x", "y", "x"))
        local = self.root / "report.json"
        args.extend(["--compare-pixels", str(local), "--fail-on-overlap"])
        out = io.StringIO()
        with redirect_stdout(out):
            local.write_bytes(b"existing report")
            with self.assertRaises(FileExistsError):
                input_profile.main(args)
            self.assertEqual(local.read_bytes(), b"existing report")
            local.unlink()
            for image in (None, "", ".", "absent.png"):
                with self.subTest(image=image):
                    invalid = {"cases": [{"image": image}]}
                    (self.root / "test.json").write_text(json.dumps(invalid), encoding="utf-8")
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        input_profile.main(args)
                    self.assertFalse(local.exists())
        self.assertEqual(out.getvalue(), "")
