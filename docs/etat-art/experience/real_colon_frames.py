"""Retrieve the 120 prespecified negative REAL-Colon frames from Figshare v2."""

import argparse
import csv
import hashlib
import io
import json
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from xml.etree import ElementTree

RECORD = "https://api.figshare.com/v2/articles/22202866/versions/2"
DOI = "10.25452/figshare.plus.22202866.v2"
VIDEO_INFO = "6274dba4f0e3af8f2ebe7108f7b37ca9cb60db9341d72dde9ed13bb2ee0c1240"
VIDEOS = ("002-001", "002-012", "002-013", "002-015")
BINS = 30


def small_file(entry):
    with urlopen(entry["download_url"], timeout=90) as response:
        data = response.read()
    if (
        len(data) != entry["size"]
        or hashlib.md5(data, usedforsecurity=False).hexdigest() != entry["computed_md5"]
    ):
        raise ValueError(f"Figshare checksum or size mismatch for {entry['name']}")
    return data


def negative_annotations(data, video, length):
    result = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            xml = archive.extractfile(member).read()
            root = ElementTree.fromstring(xml)
            filename = root.findtext("filename")
            if root.tag != "annotation" or root.findall(".//object"):
                raise ValueError(f"Expected a negative annotation in {member.name}")
            frame = int(Path(filename).stem.split("_")[1])
            if (
                filename != f"{video}_{frame}.jpg"
                or member.name != f"{video}_annotations/{video}_{frame}.xml"
            ):
                raise ValueError(f"Unexpected annotation identity in {member.name}")
            if frame in result:
                raise ValueError(f"Duplicate annotation for {filename}")
            result[frame] = hashlib.sha256(xml).hexdigest()
    if set(result) != set(range(length)):
        raise ValueError(f"Missing or unexpected annotation in {video}")
    return result


def sample_exam(video, files, length, destination):
    labels = files[f"{video}_annotations.tar.gz"]
    source = files[f"{video}_frames.tar.gz"]
    annotations = negative_annotations(small_file(labels), video, length)
    # Stream a prefix of the original compressed archive, whose members are not in time order.
    # A range request avoids downloading the remainder after all 30 strata are filled.
    request = Request(
        source["download_url"] + "?aimer=central-strata-v1", headers={"Range": "bytes=0-268435455"}
    )
    rows = {}
    with (
        urlopen(request, timeout=120) as stream,
        tarfile.open(fileobj=stream, mode="r|gz", bufsize=131072) as archive,
    ):
        for member in archive:
            if not member.isfile():
                continue
            basename = Path(member.name).name
            frame = int(Path(basename).stem.split("_")[1])
            if member.name != f"{video}_frames/{video}_{frame}.jpg" or frame not in annotations:
                raise ValueError(f"Unexpected frame {member.name}")
            # Equal-width bins over the half-open interval [0.1 N, 0.9 N).
            index = (10 * frame - length) * BINS // (8 * length)
            if not 0 <= index < BINS or index in rows:
                continue
            data = archive.extractfile(member).read()
            path = "images/" + basename
            (destination / path).write_bytes(data)
            rows[index] = {
                "video": video,
                "frame": frame,
                "bin": index,
                "path": path,
                "sha256": hashlib.sha256(data).hexdigest(),
                "xml_sha256": annotations[frame],
            }
            if len(rows) == BINS:
                break
    if len(rows) != BINS:
        raise ValueError(f"Incomplete temporal sample for {video}")
    print(f"{video}: {length} negative XML files, {len(rows)} sampled frames", flush=True)
    metadata = {
        "num_frames": length,
        "num_lesions": 0,
        "annotations_file_id": labels["id"],
        "annotations_md5": labels["computed_md5"],
        "frames_file_id": source["id"],
        "frames_publisher_md5": source["computed_md5"],
    }
    return metadata, [rows[i] for i in range(BINS)]


def acquire(folder):
    (folder / "images").mkdir(parents=True)
    with urlopen(RECORD, timeout=60) as response:
        release = json.load(response)
    if release["doi"] != DOI or release["version"] != 2:
        raise ValueError("Unexpected Figshare release")
    files = {f["name"]: f for f in release["files"]}
    info = small_file(files["video_info.csv"])
    if hashlib.sha256(info).hexdigest() != VIDEO_INFO:
        raise ValueError("Unexpected video_info.csv")
    cases = {
        row["unique_video_name"]: int(row["num_frames"])
        for row in csv.DictReader(io.StringIO(info.decode("utf-8-sig")))
        if row["unique_video_name"].startswith("002-") and int(row["num_lesions"]) == 0
    }
    if set(cases) != set(VIDEOS):
        raise ValueError("Expected the four zero-lesion procedures from cohort 002")
    with ThreadPoolExecutor(max_workers=len(cases)) as pool:
        jobs = {v: pool.submit(sample_exam, v, files, cases[v], folder) for v in VIDEOS}
        exams, frames = {}, []
        for v, job in jobs.items():
            meta, rows = job.result()
            exams[v] = meta
            frames.extend(rows)
    manifest = {
        "doi": DOI,
        "video_info_sha256": VIDEO_INFO,
        "source_license": release["license"]["name"],
        "cohort": "002",
        "exams": exams,
        "frames": frames,
    }
    (folder / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for the manifest and JPEGs")
    destination = parser.parse_args().destination
    if destination.exists():
        parser.error("Use a new destination directory")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        staging = Path(temp) / "dataset"
        acquire(staging)
        staging.rename(destination)


if __name__ == "__main__":
    main()
