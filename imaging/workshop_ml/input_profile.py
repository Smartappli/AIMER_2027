"""Inspect a local study manifest and emit aggregate input characteristics as JSON."""

import argparse
import hashlib
import json
import math
from dataclasses import replace
from itertools import product
from pathlib import Path

import numpy as np

from .descriptors import FORMATS
from .images import open_image, windows
from .profile_summary import DIMENSIONS, LABELS, partition_pairs, unique_fields


def local_file(root, name):
    if not isinstance(name, str) or not name:
        raise ValueError("Expected a local study file")
    file = (root / name).resolve(strict=True)
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("File outside the study directory")
    return file


def valid_boxes(planes, image):
    if not isinstance(planes, list) or len(planes) != image.planes:
        return False
    for boxes in planes:
        if not isinstance(boxes, list):
            return False
        for box in boxes:
            if not isinstance(box, list) or len(box) != 5:
                return False
            label, x, y, right, bottom = box
            if (
                type(label) is not int
                or label < 0
                or not all(type(v) in (float, int) and math.isfinite(v) for v in box[1:])
                or not (0 <= x < right <= image.width and 0 <= y < bottom <= image.height)
            ):
                return False
    return True


def read_manifest(manifest):
    record = json.loads(manifest.read_bytes(), object_pairs_hook=unique_fields)
    cases = record.get("cases") if isinstance(record, dict) else None
    if not isinstance(cases, list) or not cases or not all(isinstance(c, dict) for c in cases):
        raise ValueError("Expected at least one local image")
    return record


def read_cases(manifest):
    return read_manifest(manifest)["cases"]


def partition_counts(cases):
    patients = set()
    missing = 0
    for case in cases:
        value = case.get("patient")
        if value is not None and not isinstance(value, str):
            raise ValueError("Expected a text patient pseudonym")
        if value and value.strip():
            patients.add(value.strip())
        else:
            missing += 1
    return patients, {"cases": len(cases), "patients": len(patients), "missing": missing}


def shared_counts(values):
    return {f"{a}_{b}": len(values[a] & values[b]) for a, b in partition_pairs(values)}


def image_digests(paths):
    # Keep these fingerprints on the site. Only intersection sizes leave this process.
    digests = set()
    for path in paths:
        with path.open("rb") as stream:
            digests.add(hashlib.file_digest(stream, "sha256").digest())
    return digests


def pixel_digest(path):
    """Hash the decoded array tile by tile, before any model-specific normalization."""
    with open_image(path) as image:
        return _view_digest(image)


def _view_digest(image, transpose=False, flip_x=False, flip_y=False):
    """Apply one XY symmetry to every plane, preserving plane and channel order."""
    if min(image.width, image.height, image.planes) < 1:
        raise ValueError("Expected a non-empty image grid")
    grid = replace(image, width=image.height, height=image.width) if transpose else image
    digest = hashlib.sha256()
    digest.update(f"{grid.width},{grid.height},{grid.planes}\n".encode("ascii"))
    for z, x, y, w, h in windows(grid):
        # Map the output tile back to the source, including partial tiles at the edges.
        if transpose:
            x, y, w, h = y, x, h, w
        if flip_x:
            x = image.width - x - w
        if flip_y:
            y = image.height - y - h
        tile = np.asarray(image.region(z, x, y, w, h))
        if (
            tile.shape not in ((h, w), (h, w, 3))
            or tile.dtype.kind not in "biuf"
            or not np.isfinite(tile).all()
        ):
            raise ValueError("Expected finite grayscale or RGB pixels on the image grid")
        if flip_x:
            tile = tile[:, ::-1]
        if flip_y:
            tile = tile[::-1]
        if transpose:
            tile = tile.swapaxes(0, 1)
        # Preserve precision, signedness and channel layout across byte orders.
        dtype = tile.dtype.newbyteorder("<")
        digest.update(f"{dtype.str},{tile.shape}\n".encode("ascii"))
        if dtype.kind == "f":
            # Both signed zeros compare equal. Work on a private copy of this tile.
            tile = tile.astype(dtype, order="C", copy=True)
            tile[tile == 0] = 0.0
        digest.update(np.ascontiguousarray(tile, dtype=dtype))
    return digest.digest()


def _pixel_report(files, compare_orientations):
    pixels, orientations = {}, {}
    for name, paths in files.items():
        pixels[name], orientations[name] = set(), set()
        for path in paths:
            if not compare_orientations:
                pixels[name].add(pixel_digest(path))
                continue
            with open_image(path) as image:
                # Identity comes first. The minimum names the full D4 orbit, including
                # the original, so multiple copies in different orientations count once.
                variants = [
                    _view_digest(image, *flags) for flags in product((False, True), repeat=3)
                ]
            pixels[name].add(variants[0])
            orientations[name].add(min(variants))
    local = {"version": 1, "pixel_overlaps": shared_counts(pixels)}
    if compare_orientations:
        local.update(version=2, orientation_overlaps=shared_counts(orientations))
    return local


def inspect(
    manifest,
    *,
    validation_manifest=None,
    test_manifest=None,
    compare_files=False,
    pixel_report=None,
    compare_orientations=False,
):
    """Return only the catalogue profile. Pixel comparisons stay on site."""
    profile, _ = _inspect_reports(
        manifest,
        validation_manifest=validation_manifest,
        test_manifest=test_manifest,
        compare_files=compare_files,
        pixel_report=pixel_report,
        compare_orientations=compare_orientations,
    )
    return profile


def _inspect_reports(
    manifest,
    *,
    validation_manifest,
    test_manifest,
    compare_files,
    pixel_report,
    compare_orientations,
):
    if compare_orientations and pixel_report is None:
        raise ValueError("--compare-orientations requires --compare-pixels LOCAL_REPORT")
    if (
        validation_manifest is None
        and test_manifest is None
        and (compare_files or pixel_report is not None)
    ):
        raise ValueError("Image comparison needs a validation or test manifest")
    root = manifest.parent.resolve()
    cases = read_cases(manifest)
    formats = dict.fromkeys(sorted(FORMATS), 0)
    annotations = dict.fromkeys(LABELS, 0)
    dimensions = {}
    misaligned = 0
    files = {"train": set()}
    for case in cases:
        path = local_file(root, case["image"])
        if compare_files or pixel_report is not None:
            files["train"].add(path)
        with open_image(path) as image:
            formats[image.format] += 1
            for name in DIMENSIONS:
                size = int(getattr(image, name))
                lo, hi = dimensions.get(name, (size, size))
                dimensions[name] = [min(lo, size), max(hi, size)]
            if case.get("mask"):
                with open_image(local_file(root, case["mask"]), mask=True) as mask:
                    misaligned += int(not image.same_grid(mask))
                    annotations["masks"] += 1
            if "label" in case:
                label = case["label"]
                if type(label) is not int and not (isinstance(label, str) and label.strip()):
                    raise ValueError("Expected an image-level class label")
                annotations["image_labels"] += 1
            if "planes" in case:
                if not valid_boxes(case["planes"], image):
                    raise ValueError("Invalid reference boxes for the image grid")
                annotations["instances"] += 1
    profile = {
        "version": 1,
        "images": len(cases),
        "formats": formats,
        "annotations": annotations,
        "dimensions": dimensions,
        "misaligned_masks": misaligned,
    }
    if validation_manifest is None and test_manifest is None:
        return profile, {}

    manifests = [manifest]
    patients, partitions = {}, {}
    patients["train"], partitions["train"] = partition_counts(cases)
    for name, path in (("validation", validation_manifest), ("test", test_manifest)):
        if path is None:
            continue
        if any(path.samefile(previous) for previous in manifests):
            raise ValueError("Use a separate manifest for each partition")
        manifests.append(path)
        held_out = read_cases(path)
        partition_root = path.parent.resolve()
        files[name] = {local_file(partition_root, case.get("image")) for case in held_out}
        patients[name], partitions[name] = partition_counts(held_out)
    profile.update(version=2, partitions=partitions, overlaps=shared_counts(patients))
    if compare_files:
        digests = {name: image_digests(paths) for name, paths in files.items()}
        profile.update(version=3, file_overlaps=shared_counts(digests))
    local = {}
    if pixel_report is not None:
        local = _pixel_report(files, compare_orientations)
        with pixel_report.open("x", encoding="utf-8") as stream:
            print(json.dumps(local, indent=2), file=stream)
    return profile, local


def _partition_issues(profile, local, *, fail_on_overlap, require_pseudonyms):
    # Use only the aggregate reports produced in this run. Never log manifest values.
    if fail_on_overlap:
        for report, fields in (
            (profile, ("overlaps", "file_overlaps")),
            (local, ("pixel_overlaps", "orientation_overlaps")),
        ):
            for field in fields:
                for pair, count in report.get(field, {}).items():
                    if count:
                        yield f"Partition overlap in {pair} ({field})."
    if require_pseudonyms:
        for name, counts in profile["partitions"].items():
            if counts["missing"]:
                yield f"Missing patient pseudonyms in {name}."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--validation-manifest", type=Path, help="Local validation cases")
    parser.add_argument("--test-manifest", type=Path, help="Local test cases")
    parser.add_argument(
        "--compare-files",
        action="store_true",
        help="Count distinct identical image files across partitions",
    )
    parser.add_argument(
        "--compare-pixels",
        type=Path,
        metavar="LOCAL_REPORT",
        help="Count distinct identical decoded images across partitions in a new local JSON file",
    )
    parser.add_argument(
        "--compare-orientations",
        action="store_true",
        help="Also count distinct images up to exact XY quarter turns and reflections "
        "in the local --compare-pixels report",
    )
    parser.add_argument(
        "--fail-on-overlap",
        action="store_true",
        help="Exit 3 after writing reports if patient pseudonyms or any enabled image "
        "comparison show overlap across partitions",
    )
    parser.add_argument(
        "--require-pseudonyms",
        action="store_true",
        help="Exit 3 after writing reports if any compared case lacks a patient pseudonym",
    )
    args = parser.parse_args(argv)
    if args.compare_orientations and args.compare_pixels is None:
        parser.error("--compare-orientations requires --compare-pixels LOCAL_REPORT")
    if (args.fail_on_overlap or args.require_pseudonyms) and not (
        args.validation_manifest or args.test_manifest
    ):
        parser.error("Partition checks require a validation or test manifest")
    profile, local = _inspect_reports(
        args.manifest,
        validation_manifest=args.validation_manifest,
        test_manifest=args.test_manifest,
        compare_files=args.compare_files,
        pixel_report=args.compare_pixels,
        compare_orientations=args.compare_orientations,
    )
    print(json.dumps(profile, indent=2))
    issues = list(
        _partition_issues(
            profile,
            local,
            fail_on_overlap=args.fail_on_overlap,
            require_pseudonyms=args.require_pseudonyms,
        )
    )
    if issues:
        parser.exit(3, "\n".join(issues) + "\n")


if __name__ == "__main__":
    main()
