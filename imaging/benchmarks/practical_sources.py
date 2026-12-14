"""Make the small lab 17–24 samples from verified local originals.

See docs/practical-data/fieldwork/SOURCES.txt for filenames, URLs and licences.
Normal use of the lab only reads the bundled samples.
"""

import argparse
import csv
import hashlib
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "fieldwork"
ORIGINALS = {
    "hrf.png": "a1e1be59aa447f8ce082f7fa809997ab369a2b137cb6c4202abc647c7ccf6456",
    "kidney.tif": "80c0799bc58b08cf6eaa53ecd202305eb42fd7bc73746cb6c5064dbeae7e8476",
    "chelsea.png": "596aa1e7cb875eb79f437e310381d26b338a81c2da23439704a73c4651e8c4bb",
    "retina.jpg": "38a07f36f27f095e818aea7b96d34202c05176d30253c66733f2e00379e9e0e6",
    "har.zip": "c00b803081a5c797cd5e4b83700a9810b38d53d9d84e01917e090e1fdbc81031",
    "iris.csv": "daaeb5e3e889d07fbdd44544f5a39fe2372a07172e25899d577be0ad74df9e65",
    "wine.csv": "70ba539f750faef04eb4859f68cf67f13676d42fafce8e4f85982705953c219a",
    "zoo.csv": "0d758320c34e46a2331e5a0b5c9cf41866bcdf9343ca108d6644584e24e0da7b",
}
ANIMALS = ("bass", "chicken", "dolphin", "duck", "kiwi", "penguin")
TRAITS = ("feathers", "eggs", "milk", "airborne", "aquatic", "predator", "toothed", "fins")


def write_table(name, columns, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def prepare_images(folder):
    (DATA / "hrf.png").write_bytes((folder / "hrf.png").read_bytes())
    with Image.open(folder / "kidney.tif") as stack:
        for z in (6, 7, 8):
            stack.seek(3 * z + 1)
            crop = np.asarray(stack)[176:336, 176:336]
            Image.fromarray((crop // 16).astype("uint8")).save(DATA / f"kidney-{z}.png")
    with Image.open(folder / "chelsea.png") as cat:
        cat.crop((0, 0, 450, 300)).resize((216, 144), Image.Resampling.LANCZOS).save(
            DATA / "cat.png"
        )
    with Image.open(folder / "retina.jpg") as retina:
        for label, x in (("a", 220), ("b", 830)):
            patch = retina.crop((x, 520, x + 360, 880)).resize((144, 144), Image.Resampling.LANCZOS)
            patch.save(DATA / f"field-{label}.png")
            mask = np.asarray(patch)[:, :, 1] > 84
            Image.fromarray(mask).save(DATA / f"mask-{label}.png")


def prepare_tables(folder):
    with (
        ZipFile(folder / "har.zip") as outer,
        ZipFile(BytesIO(outer.read("UCI HAR Dataset.zip"))) as data,
    ):
        subjects, labels = [
            data.read(f"UCI HAR Dataset/train/{name}_train.txt").split()
            for name in ("subject", "y")
        ]
    pairs = dict.fromkeys((int(s), int(y)) for s, y in zip(subjects, labels, strict=True))
    write_table(
        "activities.csv",
        ("subject", "activity"),
        sorted((s, y) for s, y in pairs if s in (1, 3, 5, 6) and y in (1, 4)),
    )

    with (folder / "iris.csv").open(encoding="utf-8") as stream:
        write_table(
            "petals.csv",
            ("length_mm",),
            [
                (round(10 * float(r["petal length"])),)
                for r in csv.DictReader(stream)
                if r["class"] == "Iris-setosa"
            ],
        )
    with (folder / "wine.csv").open(encoding="utf-8") as stream:
        write_table(
            "wine.csv",
            ("flavanoids", "class"),
            [(r["Flavanoids"], r["class"]) for r in csv.DictReader(stream)],
        )
    with (folder / "zoo.csv").open(encoding="utf-8") as stream:
        write_table(
            "animals.csv",
            ("animal", "traits"),
            [
                (r["animal_name"], " ".join(t for t in TRAITS if r[t] == "1"))
                for r in csv.DictReader(stream)
                if r["animal_name"] in ANIMALS
            ],
        )


def prepare(folder):
    for name, digest in ORIGINALS.items():
        with (folder / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected original file {name}")
    DATA.mkdir(exist_ok=True)
    prepare_images(folder)
    prepare_tables(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    prepare(parser.parse_args().folder)
