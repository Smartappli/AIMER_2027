"""Prepare the small lab 25–32 fixtures from eight verified public originals.

See docs/practical-data/audit/SOURCES.txt for URLs, credits and transformations.
This optional step is separate from the offline classroom commands.
"""

import argparse
import csv
import hashlib
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "audit"
ORIGINALS = {
    "coins.png": "f8d773fc9cfa6f4d8e5942dc34d0a0788fcaed2a4fefbbed0aef5398d7ef4cba",
    "eagle.png": "928f1bbe7403b533265f56db3a6b07c835dfa8e2513f5c5075ca2f1960f6179e",
    "semeion.zip": "6fb091394714cddda5751d4e1c2781ab094e7cf15de07917fb40e581f19efc75",
    "sat.csv": "a121454cbcc631ace2b0581b10336c2d553aa7689632e653934374a759bef443",
    "seeds.zip": "5033bd71b24592fa70d9b3cc5be02332dc6d03d0b27e6655e6d553f39afab323",
    "foil.csv": "0beffa51c5b1493960d046c7d512a67d06a7884df6db599408087ee2fc2fc18a",
    "bike.csv": "e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f",
    "mpg.csv": "240f4657d747fe105f3c992251daba65f926ef54c4dec3cde34e398e8cf5da9c",
}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, fields, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def prepare_images(folder):
    with Image.open(folder / "coins.png") as image:
        image.crop((68, 13, 248, 93)).save(DATA / "coins.png")
    with Image.open(folder / "eagle.png") as image:
        image.resize((320, 354), Image.Resampling.LANCZOS).save(DATA / "eagle.png")
    with ZipFile(folder / "semeion.zip") as source:
        rows = source.read("semeion.data").decode("ascii").splitlines()
    digits = {}
    for line in rows:
        values = np.array(line.split(), dtype=float).astype(np.uint8)
        label = int(values[256:].argmax())
        if label < 6:
            digits.setdefault(label, values[:256].reshape((16, 16)))
        if len(digits) == 6:
            break
    strip = np.hstack([digits[i] for i in range(6)]) * 255
    Image.fromarray(strip).save(DATA / "digits.png")
    for key, columns in (
        ("base", slice(0, None, 3)),
        ("a", slice(0, 16)),
        ("b", slice(1, None, 3)),
        ("c", slice(0, None, 2)),
    ):
        result = strip.copy()
        if key == "a":
            result[:, columns] = 0
        else:
            for digit in np.hsplit(result, 6):
                digit[:, columns] = 0
        Image.fromarray(result).save(DATA / f"digits-{key}.png")

    # Retain all bands and the centre label of the first patch in each class.
    patches = {}
    landsat = read_csv(folder / "sat.csv")
    for row in landsat:
        patches.setdefault(row["class"], list(row.values()))
    write_csv("landsat.csv", landsat[0].keys(), patches.values())


def prepare_tables(folder):
    with ZipFile(folder / "seeds.zip") as source:
        rows = source.read("seeds_dataset.txt").decode("ascii").splitlines()
    write_csv("seeds.csv", ("class",), [(line.split()[-1],) for line in rows if line.strip()])
    for name, count, fields in (
        ("foil", 3, ("frequency", "scaled-sound-pressure")),
        ("bike", 4, ("hr", "casual", "registered", "cnt")),
        ("mpg", 3, ("car_name", "cylinders", "mpg")),
    ):
        subset = read_csv(folder / f"{name}.csv")[:count]
        write_csv(f"{name}.csv", fields, [[row[key] for key in fields] for row in subset])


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
