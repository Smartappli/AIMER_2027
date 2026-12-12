"""Retrieve positive frames from every lesion-bearing procedure of REAL-Colon cohort 002."""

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

from real_colon_frames import DOI, RECORD, VIDEO_INFO, small_file

BINS = 10


def annotated_frames(labels, video, length):
    """Check all XML identities and retain coordinates and instance IDs for positive frames."""
    positives = {}
    audit = {
        "source_boxes": 0,
        "boxes_crossing_image_boundary": 0,
        "boxes_without_visible_area": 0,
        "frames_with_only_invisible_boxes": 0,
    }
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(small_file(labels)), mode="r:gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            xml = archive.extractfile(member).read()
            root = ElementTree.fromstring(xml)
            filename = root.findtext("filename")
            frame = int(Path(filename).stem.split("_")[1])
            if (
                root.tag != "annotation"
                or filename != f"{video}_{frame}.jpg"
                or member.name != f"{video}_annotations/{video}_{frame}.xml"
                or frame in seen
            ):
                raise ValueError(f"Unexpected annotation identity in {member.name}")
            seen.add(frame)
            width, height = (int(root.findtext(f"size/{k}")) for k in ("width", "height"))
            boxes = []
            for obj in root.findall("object"):
                if obj.findtext("name") != "lesion":
                    raise ValueError(f"Unknown object in {member.name}")
                coords = [
                    int(obj.findtext(f"bndbox/{key}")) for key in ("xmin", "ymin", "xmax", "ymax")
                ]
                uid = obj.findtext("unique_id")
                if not uid.startswith(video + "_"):
                    raise ValueError(f"Unexpected lesion ID in {member.name}")
                audit["source_boxes"] += 1
                x0, y0, x1, y1 = coords
                if x0 < 0 or y0 < 0 or x1 > width or y1 > height:
                    audit["boxes_crossing_image_boundary"] += 1
                if min(x1, width) <= max(x0, 0) or min(y1, height) <= max(y0, 0):
                    audit["boxes_without_visible_area"] += 1
                    continue
                boxes.append({"lesion": uid, "xyxy": coords})
            if root.find("object") is not None and not boxes:
                audit["frames_with_only_invisible_boxes"] += 1
            if boxes:
                positives[frame] = {
                    "source_size": [width, height],
                    "boxes": boxes,
                    "xml_sha256": hashlib.sha256(xml).hexdigest(),
                }
    if seen != set(range(length)) or len(positives) < BINS:
        raise ValueError(f"Incomplete or insufficient annotations for {video}")
    return positives, audit


def acquire_exam(folder, video, length, lesions, files):
    labels = files[f"{video}_annotations.tar.gz"]
    source = files[f"{video}_frames.tar.gz"]
    positives, audit = annotated_frames(labels, video, length)
    ids = {box["lesion"] for f in positives.values() for box in f["boxes"]}
    bins = {f: rank * BINS // len(positives) for rank, f in enumerate(sorted(positives))}
    selected = {}
    # Gzip is sequential. Close the stream as soon as every positive rank stratum is filled.
    request = Request(
        source["download_url"] + "?aimer=positive-rank-v1", headers={"Range": "bytes=0-"}
    )
    with (
        urlopen(request, timeout=120) as stream,
        tarfile.open(fileobj=stream, mode="r|gz", bufsize=262144) as archive,
    ):
        for member in archive:
            if not member.isfile():
                continue
            frame = int(Path(member.name).stem.split("_")[1])
            if member.name != f"{video}_frames/{video}_{frame}.jpg" or not 0 <= frame < length:
                raise ValueError(f"Unexpected image {member.name}")
            if frame not in bins or bins[frame] in selected:
                continue
            data = archive.extractfile(member).read()
            path = "images/" + Path(member.name).name
            (folder / path).write_bytes(data)
            selected[bins[frame]] = {
                "video": video,
                "frame": frame,
                "bin": bins[frame],
                "path": path,
                "sha256": hashlib.sha256(data).hexdigest(),
                **positives[frame],
            }
            if len(selected) == BINS:
                break
    if len(selected) != BINS:
        raise ValueError(f"Incomplete positive sample for {video}")
    print(f"{video}: {len(positives)} positive frames of {length}, {lesions} lesions", flush=True)
    metadata = {
        "num_frames": length,
        "num_lesions": lesions,
        "annotated_positive_frames": len(positives),
        "annotated_lesions": sorted(ids),
        "geometry_audit": audit,
        "annotations_file_id": labels["id"],
        "annotations_md5": labels["computed_md5"],
        "frames_file_id": source["id"],
        "frames_publisher_md5": source["computed_md5"],
    }
    return metadata, [selected[i] for i in range(BINS)]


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
        row["unique_video_name"]: (int(row["num_frames"]), int(row["num_lesions"]))
        for row in csv.DictReader(io.StringIO(info.decode("utf-8-sig")))
        if row["unique_video_name"].startswith("002-") and int(row["num_lesions"]) > 0
    }
    if len(cases) != 11 or sum(n for _, n in cases.values()) != 46:
        raise ValueError("Unexpected cohort 002 case roster")
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {v: pool.submit(acquire_exam, folder, v, *cases[v], files) for v in sorted(cases)}
        exams, frames = {}, []
        for v, job in jobs.items():
            exams[v], selected = job.result()
            frames.extend(selected)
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
    parser.add_argument("destination", type=Path)
    folder = parser.parse_args().destination
    if folder.exists():
        parser.error("Use a new destination directory")
    folder.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        staged = Path(tmp) / "dataset"
        acquire(staged)
        staged.rename(folder)


if __name__ == "__main__":
    main()
