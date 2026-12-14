"""Reassemble and test the signed Windows installer in an unprivileged release job."""

import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from tools import build_hospital_package as packages
from tools import hospital_authenticode as signatures


def finalize(source, signed, output, commit, subject):
    archives = list(source.glob("aimer-win32-amd64-*.zip"))
    if len(archives) != 1 or not subject.strip() or not commit:
        raise ValueError("Expected one Windows build, its revision and an approved publisher")
    if signatures.publisher(signed) != subject:
        raise ValueError("Unexpected signing certificate subject")
    with tempfile.TemporaryDirectory(prefix="aimer-final-") as directory:
        work = Path(directory)
        archive = work / archives[0].name
        with zipfile.ZipFile(archives[0]) as src, zipfile.ZipFile(archive, "x") as dst:
            version = json.loads(src.read("aimer/version.json"))
            if version["commit"] != commit or version["platform"] != "win32":
                raise ValueError("Wrong Windows build revision")
            for entry in src.infolist():
                data = (
                    signed.read_bytes() if entry.filename == "aimer/aimer.exe" else src.read(entry)
                )
                dst.writestr(entry, data)
        if signatures.verify_archive(archive) != subject:
            raise ValueError("Windows package signature mismatch")
        scratch = work / "extracted"
        shutil.unpack_archive(archive, scratch)
        bundle = scratch / "aimer"
        if (bundle / "aimer.exe").read_bytes() != signed.read_bytes():
            raise ValueError("Extracted executable differs from the signed launcher")
        packages.smoke(bundle, scratch)
        output.mkdir(exist_ok=False)
        packages.publish(archive, output)


if __name__ == "__main__":
    finalize(
        Path("candidate"),
        Path("signed/aimer.exe"),
        Path("packages"),
        os.environ["GITHUB_SHA"],
        os.environ["AIMER_SIGNING_SUBJECT"],
    )
