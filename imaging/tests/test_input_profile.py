import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import nibabel as nib
import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from workshop_ml import adviser, input_profile, profile_summary


class InputProfileTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.manifest = self.root / "study.json"
        Image.new("L", (7, 5)).save(self.root / "private-case.png")

    def inspect(self, cases):
        self.manifest.write_text(json.dumps({"cases": cases}))
        buf = io.StringIO()
        with redirect_stdout(buf):
            input_profile.main([str(self.manifest)])
        self.assertNotIn("private", buf.getvalue())
        return profile_summary.decode(buf.getvalue().encode())

    def test_complete_partial_misaligned_and_mixed_input(self):
        case = {
            "image": "private-case.png",
            "mask": "private-case.png",
            "label": "private class",
            "planes": [[]],
        }
        report = self.inspect([case])
        for task in ("segmentation", "classification", "count"):
            self.assertEqual(profile_summary.assess(report, task)["data_status"], "ready")
        Image.new("L", (8, 4)).save(self.root / "mask.png")
        report = self.inspect([case, {"image": case["image"], "mask": "mask.png"}])
        self.assertEqual(profile_summary.assess(report, "segmentation")["data_status"], "mask_grid")
        self.assertEqual(profile_summary.assess(report, "count")["data_status"], "partial")
        report = self.inspect([{"image": case["image"]}])
        self.assertEqual(profile_summary.assess(report, "classification")["data_status"], "missing")
        nib.save(
            nib.Nifti1Image(np.zeros((7, 5, 3), dtype="uint8"), np.eye(4)), self.root / "volume.nii"
        )
        report = self.inspect(
            [case, {"image": "volume.nii"}, {"image": case["image"], "mask": "mask.png"}]
        )
        self.assertEqual(report["dimensions"]["planes"], [1, 3])
        projection = profile_summary.assess(report, "segmentation")
        self.assertEqual(projection["data_status"], "mixed_format")
        self.assertNotIn("format", projection)
        for task, count, label, issues in (
            ("segmentation", 2, "Pixel masks", ["mixed_format", "mask_grid", "partial"]),
            ("classification", 1, "One label per image", ["mixed_format", "partial"]),
            ("count", 1, "Boxes or polygons per object", ["mixed_format", "partial"]),
        ):
            with self.subTest(task=task):
                descriptors, coverage = profile_summary.assess_with_coverage(report, task)
                self.assertEqual(descriptors, profile_summary.assess(report, task))
                self.assertEqual(
                    coverage,
                    {"annotation_label": label, "annotated": count, "limitations": issues},
                )
        advice = adviser.shortlist({"goal": "segmentation", "lang": "fr", **projection}, [])
        self.assertEqual(advice["status"], "needs_data_review")

    def test_rejects_malformed_annotations_and_extra_private_fields(self):
        case = {"image": "private-case.png"}
        for key, value in (
            ("planes", []),
            ("planes", [42]),
            ("planes", [[[1, 2]]]),
            ("planes", [[[0, 0, 0, 8, 1]]]),
            ("label", None),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.inspect([{**case, key: value}])
        valid = self.inspect([case])
        for change in (
            {"private": "identifier"},
            {"images": True},
            {"formats": {}},
            {"misaligned_masks": 2},
            {"dimensions": {"width": [8, 5]}},
            {"version": 2},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile_summary.decode(json.dumps({**valid, **change}))
        for raw in ('{"version":1,"version":1}', " " * 4097):
            with self.assertRaises(ValueError):
                profile_summary.decode(raw)
        with self.assertRaises(ValueError):
            self.inspect([])

    def test_partition_manifest_comparison_counts_distinct_patients_without_disclosing_them(self):
        manifests = {}
        for name, patients in (
            ("train", [" private A", "private A", "private B", None]),
            ("validation", ["private A", "private C"]),
            ("test", ["private B", "private C", "  "]),
        ):
            folder = self.root / name
            folder.mkdir()
            image = folder / "case.png"
            if name == "train":
                Image.new("L", (7, 5)).save(image)
            else:
                # The held-out images only need to exist. Their pixels are never profiled.
                image.write_bytes(b"pixel decoding is not needed for this comparison")
            manifests[name] = folder / "manifest.json"
            cases = [{"image": image.name, "patient": p} for p in patients]
            manifests[name].write_text(json.dumps({"cases": cases}))
        buf = io.StringIO()
        with redirect_stdout(buf):
            input_profile.main(
                [
                    str(manifests["train"]),
                    "--validation-manifest",
                    str(manifests["validation"]),
                    "--test-manifest",
                    str(manifests["test"]),
                ]
            )
        for private in ("private", "case.png", "manifest.json"):
            self.assertNotIn(private, buf.getvalue())
        report = profile_summary.decode(buf.getvalue())
        self.assertEqual(report["version"], 2)
        self.assertEqual(report["images"], 4)
        self.assertEqual(report["partitions"]["train"], {"cases": 4, "patients": 2, "missing": 1})
        self.assertEqual(report["partitions"]["test"], {"cases": 3, "patients": 2, "missing": 1})
        self.assertEqual(
            report["overlaps"], {"train_validation": 1, "train_test": 1, "validation_test": 1}
        )
        for change in (
            {"partitions": {"train": report["partitions"]["train"]}},
            {
                "partitions": {
                    **report["partitions"],
                    "test": {"cases": 3, "patients": 0, "missing": 1},
                }
            },
            {
                "partitions": {
                    **report["partitions"],
                    "test": {"cases": 1, "patients": 1, "missing": 0, "patient": "private"},
                }
            },
            {
                "partitions": {
                    **report["partitions"],
                    "train": {"cases": 5, "patients": 2, "missing": 1},
                }
            },
            {"overlaps": {"train_test": 1}},
            {"overlaps": {**report["overlaps"], "train_test": True}},
            {"overlaps": {**report["overlaps"], "train_test": 3}},
            {"overlaps": {"train_test": 2, "train_validation": 2, "validation_test": 0}},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile_summary.decode(json.dumps({**report, **change}))
        for path in (manifests["train"], manifests["validation"]):
            with self.assertRaisesRegex(ValueError, "separate manifest"):
                input_profile.inspect(
                    manifests["train"],
                    validation_manifest=manifests["validation"],
                    test_manifest=path,
                )

    def test_renamed_copies_are_counted_once_even_without_matching_patients(self):
        source = self.root / "private-case.png"
        copied = self.root / "renamed.png"
        copied.write_bytes(source.read_bytes())
        self.inspect([{"image": source.name, "patient": "private A"}] * 2)
        validation = self.root / "validation.json"
        validation.write_text(
            json.dumps({"cases": [{"image": copied.name, "patient": "private B"}] * 2})
        )
        test = self.root / "test.json"
        Image.new("L", (7, 5), 1).save(self.root / "different.png")
        test.write_text(json.dumps({"cases": [{"image": "different.png"}]}))
        out = io.StringIO()
        with redirect_stdout(out):
            input_profile.main(
                [
                    str(self.manifest),
                    "--validation-manifest",
                    str(validation),
                    "--test-manifest",
                    str(test),
                    "--compare-files",
                ]
            )
        for secret in ("private", "renamed", hashlib.sha256(source.read_bytes()).hexdigest()):
            self.assertNotIn(secret, out.getvalue())
        report = profile_summary.decode(out.getvalue())
        self.assertEqual(report["version"], 3)
        self.assertFalse(any(report["overlaps"].values()))
        self.assertEqual(
            report["file_overlaps"], {"train_validation": 1, "train_test": 0, "validation_test": 0}
        )
        for change in (
            {"version": 2},
            {"file_overlaps": {}},
            {"file_overlaps": {**report["file_overlaps"], "train_test": True}},
            {"file_overlaps": {**report["file_overlaps"], "train_test": 2}},
            {"file_overlaps": {**report["file_overlaps"], "private": 1}},
            {"file_overlaps": {"train_validation": 2, "train_test": 1, "validation_test": 0}},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                profile_summary.decode(json.dumps(report | change))
        del report["file_overlaps"]
        with self.assertRaises(ValueError):
            profile_summary.decode(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "validation or test"):
            input_profile.inspect(self.manifest, compare_files=True)

    def test_pixel_comparison_has_a_separate_local_report_and_keeps_profiles_unchanged(self):
        source = self.root / "private-case.png"
        self.inspect([{"image": source.name, "patient": "private A"}])
        info = PngInfo()
        info.add_text("Comment", "private metadata")
        with Image.open(source) as image:
            image.save(self.root / "other.png", pnginfo=info)
            image.save(self.root / "another.bmp")
            image.putpixel((6, 4), 1)
            image.save(self.root / "changed.png")
        validation = self.root / "validation.json"
        validation.write_text(
            json.dumps(
                {
                    "cases": [
                        {"image": "other.png", "patient": "private B"},
                        {"image": "another.bmp"},
                    ]
                }
            )
        )
        test = self.root / "test.json"
        test.write_text(json.dumps({"cases": [{"image": "changed.png"}]}))
        local = self.root / "pixel-overlaps.json"
        out = io.StringIO()
        with redirect_stdout(out):
            input_profile.main(
                [
                    str(self.manifest),
                    "--validation-manifest",
                    str(validation),
                    "--test-manifest",
                    str(test),
                    "--compare-files",
                    "--compare-pixels",
                    str(local),
                ]
            )
        profile = profile_summary.decode(out.getvalue())
        self.assertEqual(
            profile,
            input_profile.inspect(
                self.manifest,
                validation_manifest=validation,
                test_manifest=test,
                compare_files=True,
            ),
        )
        self.assertEqual(profile["version"], 3)
        self.assertFalse(any(profile["file_overlaps"].values()))
        self.assertEqual(
            json.loads(local.read_text()),
            {
                "version": 1,
                "pixel_overlaps": {"train_validation": 1, "train_test": 0, "validation_test": 0},
            },
        )
        self.assertNotIn("private", out.getvalue())
        with self.assertRaises(FileExistsError):
            input_profile.inspect(self.manifest, test_manifest=test, pixel_report=source)
        with Image.open(source) as image:
            image.verify()

    def test_pixel_comparison_includes_all_tiles_and_planes_and_rejects_nonfinite_values(self):
        data = np.zeros((513, 2, 2), dtype=np.float32)
        nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / "train.nii")
        self.inspect([{"image": "train.nii"}])
        local = self.root / "local.json"
        with self.assertRaisesRegex(ValueError, "validation or test"):
            input_profile.inspect(self.manifest, pixel_report=local)
        test = self.root / "test.json"
        test.write_text(json.dumps({"cases": [{"image": "test.nii.gz"}]}))
        data[512, 1, 1] = np.nan
        nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / "test.nii.gz")
        with self.assertRaisesRegex(ValueError, "finite"):
            input_profile.inspect(self.manifest, test_manifest=test, pixel_report=local)
        self.assertFalse(local.exists())
        data[512, 1, 1] = 1
        nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / "test.nii.gz")
        report = input_profile.inspect(self.manifest, test_manifest=test, pixel_report=local)
        self.assertEqual(report, input_profile.inspect(self.manifest, test_manifest=test))
        self.assertEqual(report["version"], 2)
        self.assertEqual(json.loads(local.read_text())["pixel_overlaps"], {"train_test": 0})

    def test_pixel_digest_matches_signed_zero_but_preserves_small_float_differences(self):
        image = np.zeros((3, 2, 2), dtype=np.float32)
        path = self.root / "pixels.nii"

        def digest(value):
            image[2, 1, 1] = value
            nib.save(nib.Nifti1Image(image, np.eye(4)), path)
            return input_profile.pixel_digest(path)

        zero = digest(0.0)
        self.assertEqual(digest(-0.0), zero)
        self.assertNotEqual(digest(np.finfo(np.float32).tiny), zero)
        self.assertNotEqual(digest(-1.0), digest(1.0))

    def test_pixel_digest_distinguishes_shape_channels_and_type_without_byte_order_bias(self):
        def digest(data, name):
            image = nib.Nifti1Image(data, np.eye(4))
            if name == "big":
                image = nib.Nifti1Image(data, np.eye(4), header=image.header.as_byteswapped(">"))
            path = self.root / f"{name}.nii"
            nib.save(image, path)
            return input_profile.pixel_digest(path)

        data = np.full((7, 5, 1), 513, dtype=np.uint16)
        original = digest(data, "original")
        self.assertEqual(original, digest(data, "big"))
        self.assertNotEqual(original, digest(data.astype(np.int16), "signed"))
        self.assertNotEqual(original, digest(data.reshape(5, 7, 1), "reshaped"))
        rgb = self.root / "rgb.png"
        Image.new("RGB", (7, 5)).save(rgb)
        self.assertNotEqual(
            input_profile.pixel_digest(rgb), digest(np.zeros((7, 5, 3), dtype=np.uint8), "planes")
        )

    def test_orientations_require_a_local_report_and_a_held_out_manifest(self):
        self.inspect([{"image": "private-case.png"}])
        with self.assertRaisesRegex(ValueError, "compare-pixels"):
            input_profile.inspect(self.manifest, compare_orientations=True)
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as exc:
            input_profile.main([str(self.manifest), "--compare-orientations"])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("--compare-pixels", err.getvalue())
        local = self.root / "local.json"
        with self.assertRaisesRegex(ValueError, "validation or test"):
            input_profile.inspect(self.manifest, pixel_report=local, compare_orientations=True)
        self.assertFalse(local.exists())

    def test_orientation_report_counts_distinct_classes_and_preserves_exact_counts(self):
        pixels = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
        Image.fromarray(pixels).save(self.root / "private-original.png")
        Image.fromarray(np.rot90(pixels)).save(self.root / "private-turned.png")
        Image.fromarray(np.fliplr(pixels)).save(self.root / "private-reflected.png")
        cases = [{"image": name} for name in ("private-original.png", "private-turned.png")]
        self.inspect(cases * 2)
        validation = self.root / "validation.json"
        validation.write_text(json.dumps({"cases": cases}))
        test = self.root / "test.json"
        test.write_text(json.dumps({"cases": [{"image": "private-reflected.png"}]}))
        local = self.root / "local.json"
        args = [
            str(self.manifest),
            "--validation-manifest",
            str(validation),
            "--test-manifest",
            str(test),
            "--compare-files",
        ]
        before, after = io.StringIO(), io.StringIO()
        with redirect_stdout(before):
            input_profile.main(args)
        with redirect_stdout(after):
            input_profile.main([*args, "--compare-pixels", str(local), "--compare-orientations"])
        self.assertEqual(before.getvalue(), after.getvalue())
        self.assertEqual(
            json.loads(local.read_text()),
            {
                "version": 2,
                "pixel_overlaps": {"train_validation": 2, "train_test": 0, "validation_test": 0},
                "orientation_overlaps": {
                    "train_validation": 1,
                    "train_test": 1,
                    "validation_test": 1,
                },
            },
        )
        with self.assertRaises(FileExistsError):
            input_profile.inspect(
                self.manifest, test_manifest=test, pixel_report=local, compare_orientations=True
            )

    def test_orientation_comparison_handles_all_symmetries_across_partial_tiles(self):
        pixels = np.random.default_rng(5).integers(256, size=(513, 515, 3), dtype=np.uint8)
        Image.fromarray(pixels).save(self.root / "source.bmp")
        self.inspect([{"image": "source.bmp"}])
        test = self.root / "test.json"
        test.write_text(json.dumps({"cases": [{"image": "target.bmp"}]}))

        def compare(name, target, matches, exact=0):
            Image.fromarray(target).save(self.root / "target.bmp")
            local = self.root / f"{name}.json"
            input_profile.inspect(
                self.manifest, test_manifest=test, pixel_report=local, compare_orientations=True
            )
            result = json.loads(local.read_text())
            self.assertEqual(result["orientation_overlaps"], {"train_test": matches})
            self.assertEqual(result["pixel_overlaps"], {"train_test": exact})

        for flip in (False, True):
            source = np.fliplr(pixels) if flip else pixels
            for turns in range(4):
                with self.subTest(flip=flip, turns=turns):
                    compare(
                        f"{flip}-{turns}", np.rot90(source, turns), 1, int(not flip and not turns)
                    )
        compare("channels", pixels[:, :, ::-1], 0)
        changed = np.rot90(pixels).copy()
        changed[-1, -1, 2] ^= 1
        compare("changed", changed, 0)

    def test_volume_orientation_must_be_shared_by_all_planes_and_preserve_layout(self):
        data = np.arange(60, dtype=np.uint8).reshape(4, 5, 3)
        nib.save(nib.Nifti1Image(data, np.eye(4)), self.root / "source.nii")
        self.inspect([{"image": "source.nii"}])
        test = self.root / "test.json"
        test.write_text(json.dumps({"cases": [{"image": "target.nii"}]}))
        mixed = data.copy()
        mixed[:, :, 0] = np.flipud(mixed[:, :, 0])
        for name, target, expected in (
            ("rotated", np.rot90(data), 1),
            ("mixed", mixed, 0),
            ("plane-order", data[:, :, ::-1], 0),
            ("dtype", data.astype(np.uint16), 0),
        ):
            with self.subTest(name=name):
                nib.save(nib.Nifti1Image(target, np.eye(4)), self.root / "target.nii")
                local = self.root / f"{name}.json"
                input_profile.inspect(
                    self.manifest, test_manifest=test, pixel_report=local, compare_orientations=True
                )
                self.assertEqual(
                    json.loads(local.read_text())["orientation_overlaps"]["train_test"], expected
                )

        Image.fromarray(data).save(self.root / "rgb.png")
        test.write_text(json.dumps({"cases": [{"image": "rgb.png"}]}))
        local = self.root / "layout.json"
        input_profile.inspect(
            self.manifest, test_manifest=test, pixel_report=local, compare_orientations=True
        )
        self.assertEqual(json.loads(local.read_text())["orientation_overlaps"]["train_test"], 0)

    def run_partition_check(self, *args, failures=()):
        out, err = io.StringIO(), io.StringIO()
        argv = [str(self.manifest), *map(str, args)]
        with redirect_stdout(out), redirect_stderr(err):
            if failures:
                with self.assertRaises(SystemExit) as exc:
                    input_profile.main(argv)
                self.assertEqual(exc.exception.code, 3)
            else:
                input_profile.main(argv)
                self.assertEqual(err.getvalue(), "")
        for field in failures:
            self.assertIn(field, err.getvalue())
        self.assertNotRegex(err.getvalue(), r"[0-9]|[a-fA-F]{16}")
        for secret in ("private", str(self.root), self.manifest.name):
            self.assertNotIn(secret, out.getvalue() + err.getvalue())
        return profile_summary.decode(out.getvalue()), err.getvalue()

    def test_partition_gates_need_a_second_manifest(self):
        for flag in ("--fail-on-overlap", "--require-pseudonyms"):
            out = io.StringIO()
            with self.subTest(flag=flag), redirect_stdout(out), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    input_profile.main([str(self.manifest), flag])
                self.assertEqual(exc.exception.code, 2)
                self.assertEqual(out.getvalue(), "")

    def test_declared_overlap_and_missing_pseudonyms_are_independent(self):
        train = {"image": "private-case.png", "patient": "private A"}
        self.inspect([train])
        validation = self.root / "private-validation.json"
        test = self.root / "private-test.json"
        args = ("--validation-manifest", validation, "--test-manifest", test)
        validation.write_text(json.dumps({"cases": [train | {"patient": " private B "}]}))
        shared = train | {"patient": "private B"}
        test.write_text(json.dumps({"cases": [shared]}))
        original, _ = self.run_partition_check(*args, "--require-pseudonyms")
        gated, err = self.run_partition_check(
            *args, "--fail-on-overlap", failures=("overlaps", "validation_test")
        )
        self.assertEqual(gated, original)
        self.assertNotIn("train_", err)
        self.assertNotIn("file_overlaps", err)

        test.write_text(json.dumps({"cases": [train | {"patient": "   "}]}))
        original, _ = self.run_partition_check(*args, "--fail-on-overlap")
        gated, err = self.run_partition_check(*args, "--require-pseudonyms", failures=("test",))
        self.assertEqual(gated, original)
        self.assertNotIn("overlaps", err)

        self.inspect([{"image": "private-case.png"}])
        test.write_text(json.dumps({"cases": [shared]}))
        self.run_partition_check(
            *args,
            "--fail-on-overlap",
            "--require-pseudonyms",
            failures=("train", "validation_test"),
        )

    def test_image_overlap_gate_only_uses_enabled_checks_and_preserves_local_report(self):
        data = np.arange(15, dtype=np.uint8).reshape(3, 5)
        Image.fromarray(data).save(self.root / "private-case.png")
        self.inspect([{"image": "private-case.png", "patient": "private A"}])
        test = self.root / "private-test.json"
        case = {"image": "private-copy.png", "patient": "private B"}
        test.write_text(json.dumps({"cases": [case]}))
        target = self.root / case["image"]
        target.write_bytes((self.root / "private-case.png").read_bytes())
        args = ("--test-manifest", test, "--fail-on-overlap", "--require-pseudonyms")
        original, _ = self.run_partition_check(*args)
        profile, _ = self.run_partition_check(
            *args, "--compare-files", failures=("file_overlaps", "train_test")
        )
        self.assertEqual(profile["file_overlaps"], {"train_test": 1})
        for turned in (False, True):
            with self.subTest(turned=turned):
                local = self.root / f"private-report-{turned}.json"
                if turned:
                    Image.fromarray(np.rot90(data)).save(target)
                    self.run_partition_check(*args, "--compare-files")
                field = "orientation_overlaps" if turned else "pixel_overlaps"
                profile, err = self.run_partition_check(
                    *args,
                    "--compare-pixels",
                    local,
                    *(["--compare-orientations"] if turned else []),
                    failures=(field, "train_test"),
                )
                self.assertEqual(profile, original)
                report = json.loads(local.read_text())
                self.assertEqual(report[field], {"train_test": 1})
                if turned:
                    self.assertEqual(report["pixel_overlaps"], {"train_test": 0})
                    self.assertNotIn("pixel_overlaps", err)

    def test_optional_partition_and_missing_pseudonyms(self):
        self.inspect([{"image": "private-case.png", "patient": "local A"}])
        other = self.root / "other.json"

        def case(value):
            other.write_text(json.dumps({"cases": [{"image": "private-case.png", **value}]}))

        for value in ({}, {"patient": None}, {"patient": " "}):
            case(value)
            report = input_profile.inspect(self.manifest, test_manifest=other)
            self.assertEqual(report["overlaps"], {"train_test": 0})
            self.assertEqual(
                report["partitions"]["test"], {"cases": 1, "patients": 0, "missing": 1}
            )
            self.assertEqual(report, profile_summary.decode(json.dumps(report)))
        case({"patient": 8})
        with self.assertRaisesRegex(ValueError, "text patient pseudonym"):
            input_profile.inspect(self.manifest, test_manifest=other)
        case({"patient": "local B"})
        report = input_profile.inspect(self.manifest, validation_manifest=other)
        self.assertEqual(report["overlaps"], {"train_validation": 0})
        self.assertEqual(report["partitions"]["validation"]["missing"], 0)
