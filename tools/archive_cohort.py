"""Prepare synthetic AIMERREC v1 objects for a paired migration study.

All key seeds and plaintexts are derived from public study labels. The envelope
writer uses normal, fresh randomness. Repeated preparations produce the same
plaintexts and different valid ciphertexts.
"""

import argparse
import hashlib
import io
import json
import os
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from django.test import override_settings

from tools.fixtures.medical_kms import FixtureKMS, der
from website import envelope, record_keys

TENANT = "71"
SIZES = (4096, 65536, 2097169)
VERSIONS = ("v1", "v2", "v3")


@contextmanager
def study_keys(directory, active="v3", revoked=()):
    """Provide an isolated, in-memory test KMS for this cohort and registry state."""
    if active not in VERSIONS or active in revoked or set(revoked).difference(VERSIONS):
        raise ValueError("Invalid active or revoked study key version")
    keys = {}
    entries = {}
    for generation in VERSIONS:
        seed = f"AIMER public archive migration study {generation}".encode("ascii")
        kem = mlkem.MLKEM768PrivateKey.from_seed_bytes(hashlib.sha512(seed + b" KEM").digest())
        sign = mldsa.MLDSA65PrivateKey.from_seed_bytes(hashlib.sha256(seed + b" sign").digest())
        state = "active" if generation == active else "retired"
        entry = {"state": "revoked" if generation in revoked else state, "region": "eu-central-1"}
        for role, key in (("kem", kem), ("sign", sign)):
            arn = f"arn:aws:kms:eu-central-1:000000000000:key/study-{generation}-{role}"
            entry[role] = arn
            entry[role + "_sha256"] = hashlib.sha256(der(key)).hexdigest()
            keys[arn] = key
        entries[generation] = entry
    with TemporaryDirectory(dir=directory) as private_directory:
        registry = Path(private_directory) / "registry.json"
        registry.write_text(
            json.dumps({TENANT: {"active": active, "versions": entries}}), encoding="utf-8"
        )
        kms = FixtureKMS(private_directory)
        with (
            patch.object(kms, "private", new=keys.__getitem__),
            patch.object(record_keys, "kms_client", return_value=kms),
            override_settings(MEDICAL_KEYRING=str(registry)),
        ):
            yield kms


def writer_identity():
    if hasattr(record_keys, "oqs_backend"):
        backend, backend_version = "liboqs", record_keys.oqs_backend().oqs_version()
    else:
        backend, backend_version = "cryptography", version("cryptography")
    identity = {"backend": backend, "backend_version": backend_version}
    for module in (envelope, record_keys):
        # Text reading normalizes CRLF and LF checkouts to the same source hash.
        source = Path(module.__file__).read_text(encoding="utf-8").encode("utf-8")
        identity[module.__name__.split(".")[-1] + "_sha256"] = hashlib.sha256(source).hexdigest()
    return identity


def write_record(directory, generation, size, replica):
    label = f"AIMER archive study/{generation}/{size}/{replica}"
    cleartext = hashlib.shake_256(label.encode("ascii")).digest(size)
    identifier = uuid5(NAMESPACE_URL, label)
    key = f"hospitals/{TENANT}/{identifier}/synthetic.bin"
    archive = directory / f"{identifier}.aimer"
    with archive.open("xb") as target:
        envelope.seal(key, io.BytesIO(cleartext), target)
    return {
        "key": key,
        "version": generation,
        "size": size,
        "file": archive.name,
        "plaintext_sha256": hashlib.sha256(cleartext).hexdigest(),
        "ciphertext_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    }


def build_cohort(directory, replicates=4):
    """Publish a complete manifest last. Never replace an existing cohort directory."""
    if replicates < 1:
        raise ValueError("replicates must be positive")
    destination = Path(directory)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"Cohort destination already exists: {destination}")
    writer = writer_identity()
    with TemporaryDirectory(dir=destination.parent) as staging:
        stage = Path(staging)
        records = []
        for generation in VERSIONS[:2]:
            with study_keys(stage, active=generation):
                for size in SIZES:
                    for replica in range(replicates):
                        records.append(write_record(stage, generation, size, replica))
        manifest = stage / "manifest.json"
        manifest.write_text(
            json.dumps({"schema": 1, "writer": writer, "records": records}, indent=2) + "\n",
            encoding="utf-8",
        )
        # mkdir also arbitrates concurrent preparations on the same destination.
        destination.mkdir()
        for record in records:
            (stage / record["file"]).rename(destination / record["file"])
        manifest.rename(destination / manifest.name)
    return destination / "manifest.json"


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--replicates", type=int, default=4)
    args = parser.parse_args()
    print(build_cohort(args.directory, args.replicates))
