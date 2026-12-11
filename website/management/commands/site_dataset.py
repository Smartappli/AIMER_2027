"""Seal or restore an institution-local dataset archive bound to a tenant and a study asset ID."""

import os
import shutil
import tarfile
from getpass import getuser
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory, TemporaryFile
from uuid import UUID

from django.core.management.base import BaseCommand, CommandError

from website import envelope
from website.medical_storage import audit


def restore_files(pack, destination):
    destination = destination.resolve(strict=True)
    remaining = envelope.MAX_BYTES
    for index, member in enumerate(pack):
        if index >= 100000 or member.size > remaining or not (member.isfile() or member.isdir()):
            raise CommandError("Invalid dataset member or dataset limit reached")
        entry = tarfile.data_filter(member, destination)
        path = (destination / entry.name).resolve()
        if not path.is_relative_to(destination) or path == destination:
            raise CommandError("Invalid dataset path")
        if entry.isdir():
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            continue
        remaining -= entry.size
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with pack.extractfile(entry) as source, path.open("xb") as target:
            shutil.copyfileobj(source, target, envelope.CHUNK)


class Command(BaseCommand):
    help = "Protect a site's local images, annotations and manifests, or restore them to a private processing volume."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=("seal", "open"))
        parser.add_argument("institution", type=int)
        parser.add_argument("asset", type=UUID)
        parser.add_argument("source", type=Path)
        parser.add_argument("destination", type=Path)

    def handle(self, *args, **opts):
        action = opts["action"]
        src = Path(opts["source"]).resolve(strict=True)
        dst = Path(opts["destination"]).absolute()
        if dst.exists() or dst.is_symlink() or not dst.parent.is_dir():
            raise CommandError("Choose a new destination in an existing private directory")
        key = f"hospitals/{opts['institution']}/{opts['asset']}/site-dataset.tar"
        envelope.identity(key)
        try:
            actor = "operator:" + getuser()
        except OSError:
            if not hasattr(os, "getuid"):
                raise
            actor = f"operator:uid={os.getuid()}"
        try:
            with TemporaryFile() as archive:
                if action == "seal":
                    if not src.is_dir() or dst.resolve().is_relative_to(src):
                        raise CommandError("Use a dataset directory and an external destination")
                    with tarfile.open(fileobj=archive, mode="w", dereference=False) as pack:
                        for file in sorted(src.rglob("*")):
                            if file.is_symlink() or not (file.is_file() or file.is_dir()):
                                raise CommandError("Unsupported dataset entry")
                            pack.add(file, arcname=str(file.relative_to(src)), recursive=False)
                    archive.seek(0)
                    with NamedTemporaryFile(dir=dst.parent, delete=False) as output:
                        temporary = Path(output.name)
                    try:
                        with temporary.open("wb") as target:
                            envelope.seal(key, archive, target)
                        audit(key, actor, action, "verified")
                        os.link(temporary, dst)
                    finally:
                        temporary.unlink(missing_ok=True)
                else:
                    with src.open("rb") as source:
                        envelope.unseal(key, source, archive)
                    archive.seek(0)
                    with (
                        TemporaryDirectory(dir=dst.parent) as stage,
                        tarfile.open(fileobj=archive, mode="r:") as pack,
                    ):
                        payload = Path(stage) / "dataset"
                        payload.mkdir(mode=0o700)
                        restore_files(pack, payload)
                        audit(key, actor, action, "verified")
                        payload.rename(dst)
        except Exception:
            audit(key, actor, action, "failed")
            raise
        self.stdout.write("Completed the institution-local dataset operation.")
