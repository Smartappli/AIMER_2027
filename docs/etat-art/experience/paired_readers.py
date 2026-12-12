"""Prepare two blinded contour reading lists and compare returned masks at native resolution."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image

READERS = ("A", "B")
REFERENCE = "7586962e09eaa742a1687abd1c0bb7325f18170e7bbba9039dfb9133274109ed"


def ordered(ids, salt):
    return sorted(ids, key=lambda uid: hashlib.sha256(f"{salt}/{uid}".encode()).digest())


def prepare(archive, destination):
    baseline = Path(__file__).with_name("held-out-predictions.json").read_bytes()
    if hashlib.sha256(baseline).hexdigest() != REFERENCE:
        raise ValueError("Unexpected baseline report")
    dataset = json.loads(baseline)["dataset"]
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != dataset["archive_sha256"]:
            raise ValueError("Unexpected Kvasir-SEG archive")
    if destination.exists():
        raise FileExistsError("Use a new reading directory")
    ids = ordered(dataset["partition_ids"]["parent"], "reader-panel-v1")[:24]
    with TemporaryDirectory(dir=destination.parent) as tmp, ZipFile(archive) as source:
        stage = Path(tmp) / "panel"
        key = {uid: {} for uid in ids}
        for reader in READERS:
            folder = stage / reader
            (folder / "images").mkdir(parents=True)
            (folder / "masks").mkdir()
            (folder / "guide.fr.md").write_bytes(
                Path(__file__).with_name("lecture-independante.fr.md").read_bytes()
            )
            with (folder / "readings.csv").open("w", newline="", encoding="utf-8") as out:
                rows = csv.writer(out)
                rows.writerow(["case", "status", "reason"])
                for rank, uid in enumerate(ordered(ids, "reader-" + reader), 1):
                    alias = f"{reader}{rank:02d}"
                    key[uid][reader] = alias
                    path = folder / "images" / f"{alias}.jpg"
                    path.write_bytes(source.read(f"Kvasir-SEG/images/{uid}.jpg"))
                    with Image.open(path) as image:
                        key[uid]["size"] = list(image.size)
                    rows.writerow([alias, "pending", ""])
        (stage / "coordinator.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
        stage.rename(destination)


def load_mask(path, size):
    with Image.open(path) as image:
        if image.format != "PNG" or list(image.size) != size:
            raise ValueError(f"{path.name}: expected a native-size PNG")
        rgb = np.asarray(image.convert("RGBA"))
    values = rgb[:, :, 0]
    if (
        np.any(rgb[:, :, 3] != 255)
        or np.any(rgb[:, :, :3] != values[:, :, None])
        or not (np.isin(values, [0, 1]).all() or np.isin(values, [0, 255]).all())
    ):
        raise ValueError(f"{path.name}: expected an opaque binary grayscale mask")
    return values != 0


def compare(directory):
    key = json.loads((directory / "coordinator.json").read_bytes())
    sheets = {}
    for reader in READERS:
        with (directory / reader / "readings.csv").open(encoding="utf-8-sig", newline="") as src:
            rows = list(csv.DictReader(src))
        sheets[reader] = {r["case"]: r for r in rows}
        if len(rows) != len(key) or set(sheets[reader]) != {k[reader] for k in key.values()}:
            raise ValueError(f"Unexpected or duplicate reading IDs for {reader}")
    results, scores = [], []
    for uid, case in key.items():
        masks, statuses = {}, {}
        for reader in READERS:
            row = sheets[reader][case[reader]]
            status = row["status"]
            if status not in {"pending", "complete", "unreadable"}:
                raise ValueError(f"Unknown status at {row['case']}")
            if status == "unreadable" and not row["reason"].strip():
                raise ValueError(f"Missing exclusion reason at {row['case']}")
            statuses[reader] = {"status": status, "reason": row["reason"]}
            if status == "complete":
                path = directory / reader / "masks" / (row["case"] + ".png")
                masks[reader] = load_mask(path, case["size"])
        result = {
            "source_id": uid,
            "readings": statuses,
            "needs_adjudication": True
            if any(v["status"] == "unreadable" for v in statuses.values())
            else None,
        }
        if len(masks) == 2:
            a, b = masks.values()
            n = int(a.sum() + b.sum())
            delta = int(np.count_nonzero(a != b))
            result.update(
                dice=2 * int((a & b).sum()) / n if n else 1.0,
                different_pixels=delta,
                needs_adjudication=delta != 0,
            )
            scores.append(result["dice"])
        results.append(result)
    return {
        "assigned": len(key),
        "paired": len(scores),
        "median_paired_dice": median(scores) if scores else None,
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    pack = modes.add_parser("prepare")
    pack.add_argument("archive", type=Path)
    pack.add_argument("directory", type=Path)
    score = modes.add_parser("compare")
    score.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.archive, args.directory)
    else:
        print(json.dumps(compare(args.directory), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
