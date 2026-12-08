"""Rotate a record, or migrate an inventoried legacy record, with a conditional write."""

import hashlib
from contextlib import closing
from tempfile import TemporaryFile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from website import envelope, storage
from website.medical_storage import audit


class Command(BaseCommand):
    help = "Re-encrypt one versioned RustFS object with the institution's active key."

    def add_arguments(self, parser):
        parser.add_argument("key")
        parser.add_argument(
            "--legacy-sha256", help="Trusted plaintext checksum for a legacy object"
        )

    def handle(self, *args, **opts):
        key = opts["key"]
        envelope.identity(key)
        bucket = settings.OBJECT_BUCKET
        objects = storage.client("operator:rekey")
        raw = objects.raw
        if raw.get_bucket_versioning(Bucket=bucket).get("Status") != "Enabled":
            raise CommandError("Enable versioning and verify your independent backup first")
        original = raw.get_object(Bucket=bucket, Key=key)
        try:
            with (
                closing(original["Body"]) as src,
                TemporaryFile() as plain,
                TemporaryFile() as sealed,
            ):
                if checksum := opts.get("legacy_sha256"):
                    digest = hashlib.sha256()
                    while block := src.read(envelope.CHUNK):
                        plain.write(block)
                        digest.update(block)
                    plain.seek(0)
                    if (
                        digest.hexdigest() != checksum
                        or plain.read(len(envelope.MAGIC)) == envelope.MAGIC
                    ):
                        raise CommandError("Legacy inventory mismatch")
                else:
                    envelope.unseal(key, src, plain)
                plain.seek(0)
                envelope.seal(key, plain, sealed)
                if sealed.tell() > 5 * 1024**3:
                    raise CommandError(
                        "Conditional single-object rotation supports objects up to 5 GiB"
                    )
                sealed.seek(0)
                with TemporaryFile() as verification:
                    envelope.unseal(key, sealed, verification)
                sealed.seek(0)
                raw.put_object(Bucket=bucket, Key=key, Body=sealed, IfMatch=original["ETag"])
            audit(key, "operator:rekey", "rotate", "verified")
        except Exception:
            audit(key, "operator:rekey", "rotate", "failed")
            raise
        self.stdout.write("Verified and stored the new encrypted version.")
