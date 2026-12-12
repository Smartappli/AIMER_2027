"""Measure paired medical archive migration strategies with disposable local services."""

import argparse
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
from collections.abc import Iterable
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from unittest.mock import patch

import django
from cryptography.hazmat.backends.openssl import backend
from django.conf import settings
from django.core.management import call_command

from website import envelope, record_keys

from .archive_budget import normalize_required_ids, plan_single_revocation
from .archive_cohort import study_keys

# Four treatments: balance position and immediate predecessor in every block of four.
ORDERS = (
    ("retain", "selective", "budgeted", "full"),
    ("selective", "full", "retain", "budgeted"),
    ("full", "budgeted", "selective", "retain"),
    ("budgeted", "retain", "full", "selective"),
)
KEY_STATES = {
    "baseline": (),
    "revoke_v1": ("v1",),
    "revoke_v2": ("v2",),
    "revoke_v1_v2": ("v1", "v2"),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass
class Counts:
    get_public_key: int = 0
    decapsulate: int = 0
    sign: int = 0
    version_checks: int = 0
    object_gets: int = 0
    object_puts: int = 0
    bytes_read: int = 0
    bytes_written: int = 0


class CountedKMS:
    def __init__(self, client, counts):
        self.client = client
        self.counts = counts

    def get_public_key(self, **kwargs):
        self.counts.get_public_key += 1
        return self.client.get_public_key(**kwargs)

    def decapsulate(self, **kwargs):
        self.counts.decapsulate += 1
        return self.client.decapsulate(**kwargs)

    def sign(self, **kwargs):
        self.counts.sign += 1
        return self.client.sign(**kwargs)


class CountedBody(io.BytesIO):
    def __init__(self, data, counts):
        super().__init__(data)
        self.counts = counts

    def read(self, size=-1):
        data = super().read(size)
        self.counts.bytes_read += len(data)
        return data


class VersionedObject:
    """Keep immutable object versions; use an opaque generation number as the ETag."""

    def __init__(self, key, initial):
        self.key = key
        self.versions = [initial]
        self.counts = Counts()

    def get_bucket_versioning(self, *, Bucket):
        if Bucket != settings.OBJECT_BUCKET:
            raise ValueError("Unexpected bucket")
        self.counts.version_checks += 1
        return {"Status": "Enabled"}

    def get_object(self, *, Bucket, Key):
        if (Bucket, Key) != (settings.OBJECT_BUCKET, self.key):
            raise ValueError("Unexpected object")
        self.counts.object_gets += 1
        return {
            "Body": CountedBody(self.versions[-1], self.counts),
            "ETag": str(len(self.versions)),
        }

    def put_object(self, *, Bucket, Key, IfMatch, Body):
        if (Bucket, Key, IfMatch) != (settings.OBJECT_BUCKET, self.key, str(len(self.versions))):
            raise ValueError("Conditional write failed")
        data = Body.read()
        self.counts.object_puts += 1
        self.counts.bytes_written += len(data)
        self.versions.append(data)


def require_counts(actual, expected):
    if actual != expected:
        raise ValueError(f"Unexpected operation counts: {actual!r}, expected {expected!r}")


def header_version(data):
    start = len(envelope.MAGIC) + 4
    end = start + int.from_bytes(data[len(envelope.MAGIC) : start], "big")
    return json.loads(data[start:end])["version"], end


@contextmanager
def measure_services(store, registry_directory, revoked=()):
    from website import medical_storage, storage
    from website.management.commands import seal_medical_record

    store.counts = Counts()
    objects = medical_storage.MedicalStorage(store, "study")
    with study_keys(registry_directory, active="v3", revoked=revoked) as kms:
        counted = CountedKMS(kms, store.counts)
        with (
            patch.object(record_keys, "kms_client", new=lambda region: counted),
            patch.object(storage, "client", new=lambda actor: objects),
            patch.object(medical_storage, "audit", new=lambda *args: None),
            patch.object(seal_medical_record, "audit", new=lambda *args: None),
        ):
            yield objects


def recovery(store, record, version_id, registry, revoked=()):
    denied = version_id in revoked
    data = store.versions[-1]
    with measure_services(store, registry, revoked) as objects:
        start = perf_counter_ns()
        try:
            with objects.get_object(Bucket=settings.OBJECT_BUCKET, Key=store.key)["Body"] as plain:
                content = plain.read()
        except record_keys.UnavailableKey:
            if not denied:
                raise
            outcome = "revoked"
        else:
            if (
                denied
                or len(content) != record["size"]
                or digest(content) != record["plaintext_sha256"]
            ):
                raise ValueError(f"Unexpected recovery result for {store.key}")
            outcome = "exact"
        measured_version, end = header_version(data)
        if measured_version != version_id:
            raise ValueError(f"Unexpected envelope key version for {store.key}")
        elapsed = perf_counter_ns() - start
    expected = Counts(object_gets=1, bytes_read=end)
    if not denied:
        expected = Counts(get_public_key=2, decapsulate=1, object_gets=1, bytes_read=len(data))
    require_counts(store.counts, expected)
    return {"outcome": outcome, "elapsed_ns": elapsed, **asdict(store.counts)}


def migrate(store, record, strategy, registry, selected=()):
    rotate = (
        strategy == "full"
        or (strategy == "selective" and record["version"] == "v1")
        or (strategy == "budgeted" and store.key in selected)
    )
    original = store.versions[-1]
    with measure_services(store, registry):
        start = perf_counter_ns()
        if rotate:
            call_command("seal_medical_record", store.key, stdout=io.StringIO())
        elapsed = perf_counter_ns() - start
    expected = Counts()
    if rotate:
        expected = Counts(
            get_public_key=6,
            decapsulate=2,
            sign=1,
            version_checks=1,
            object_gets=1,
            object_puts=1,
            bytes_read=len(original),
            bytes_written=len(original),
        )
    require_counts(store.counts, expected)
    if len(store.versions) != 1 + int(rotate) or store.versions[0] != original:
        raise ValueError("Unexpected object version history")
    return "v3" if rotate else record["version"], {"elapsed_ns": elapsed, **asdict(store.counts)}


def corpus_file(root, name):
    if (
        not isinstance(name, str)
        or PureWindowsPath(name).anchor
        or ".." in PureWindowsPath(name).parts
    ):
        raise ValueError("Expected a relative corpus filename")
    file = (root / name).resolve(strict=True)
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("File outside the corpus")
    return file


def revision():
    root = Path(__file__).resolve().parents[1]
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except OSError, subprocess.CalledProcessError:
        return None


def reader_source_hashes():
    hashes = {}
    for name in (
        __name__,
        "tools.archive_budget",
        "tools.archive_cohort",
        "tools.fixtures.medical_kms",
        "website.envelope",
        "website.record_keys",
        "website.medical_storage",
        "website.management.commands.seal_medical_record",
    ):
        file = Path(sys.modules[name].__file__)
        hashes[file.stem] = digest(file.read_text(encoding="utf-8").encode("utf-8"))
    return hashes


def run_study(
    corpus: Path, budget_bytes: int | None = None, *, required_ids: Iterable[str] = ()
) -> dict:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")
    django.setup()
    root = corpus.resolve(strict=True)
    manifest_data = corpus_file(root, "manifest.json").read_bytes()
    manifest = json.loads(manifest_data)
    if (
        manifest["schema"] != 1
        or not manifest["records"]
        or not isinstance(manifest["writer"], dict)
    ):
        raise ValueError("Invalid archive corpus manifest")
    if budget_bytes is not None and (type(budget_bytes) is not int or budget_bytes < 0):
        raise ValueError("The rewrite budget must be a nonnegative integer")
    required = normalize_required_ids(required_ids)
    inventory, rows = [], []
    initial_objects, seen_files = {}, set()
    with TemporaryDirectory() as registry:
        for record in manifest["records"]:
            key, initial_version = record["key"], record["version"]
            archive = corpus_file(root, record["file"])
            if (
                initial_version not in {"v1", "v2"}
                or key in initial_objects
                or archive in seen_files
            ):
                raise ValueError("Unexpected key version or duplicate corpus member")
            seen_files.add(archive)
            initial = archive.read_bytes()
            if digest(initial) != record["ciphertext_sha256"]:
                raise ValueError(f"Ciphertext checksum mismatch for {key}")
            identity = {"key": key, "version": initial_version, "size": record["size"]}
            checked = recovery(VersionedObject(key, initial), record, initial_version, registry)
            inventory.append({**identity, **checked})
            initial_objects[key] = initial
        items = [(row["key"], row["version"], row["bytes_read"]) for row in inventory]
        selective_cost = sum(size for _, generation, size in items if generation == "v1")
        if budget_bytes is None:
            budget_bytes = selective_cost
        start = perf_counter_ns()
        selected = plan_single_revocation(items, budget_bytes, required_ids=required)
        planning_elapsed = perf_counter_ns() - start
        if not selected.issubset(initial_objects):
            raise ValueError("The allocation references keys outside the inventory")
        planned_bytes = sum(len(initial_objects[key]) for key in selected)
        if planned_bytes > budget_bytes:
            raise ValueError("The allocation exceeds the rewrite budget")
        for index, record in enumerate(manifest["records"]):
            key = record["key"]
            initial = initial_objects[key]
            for position, strategy in enumerate(ORDERS[index % len(ORDERS)], 1):
                store = VersionedObject(key, initial)
                final_version, migration = migrate(store, record, strategy, registry, selected)
                results = {
                    scenario: recovery(store, record, final_version, registry, revoked)
                    for scenario, revoked in KEY_STATES.items()
                }
                if strategy == "budgeted" and key in required:
                    for scenario in ("revoke_v1", "revoke_v2"):
                        if results[scenario]["outcome"] != "exact":
                            raise ValueError(
                                f"Required object {key} was not restored in {scenario}"
                            )
                rows.append(
                    {
                        "key": key,
                        "version": record["version"],
                        "size": record["size"],
                        "strategy": strategy,
                        "order": position,
                        "initial_sha256": record["ciphertext_sha256"],
                        "final_version": final_version,
                        "migration": migration,
                        "recovery": results,
                    }
                )
    actual_bytes = sum(
        row["migration"]["bytes_written"] for row in rows if row["strategy"] == "budgeted"
    )
    if actual_bytes != planned_bytes:
        raise ValueError("The executed migration differs from the planned allocation")
    return {
        "schema": 1,
        "writer": manifest["writer"],
        "manifest_sha256": digest(manifest_data),
        "budget_bytes": budget_bytes,
        "required_ids": sorted(required),
        "selective_cost_bytes": selective_cost,
        "planning_elapsed_ns": planning_elapsed,
        "environment": {
            "reader_revision": revision(),
            "reader_source_sha256": reader_source_hashes(),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "cryptography": version("cryptography"),
            "openssl": backend.openssl_version_text(),
            "kms": "local fixture with real cryptographic operations",
            "storage": "versioned in-memory object, conditional writes",
            "audit": "no-op",
            "clock": "perf_counter_ns",
        },
        "inventory": inventory,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--budget-bytes", type=int, help="Maximum object bytes rewritten by the budgeted strategy"
    )
    parser.add_argument(
        "--require-record",
        action="append",
        default=[],
        metavar="ID",
        help="Object key that must survive either single revocation (repeat for multiple records)",
    )
    args = parser.parse_args()
    if args.output.exists() and args.output.resolve().is_relative_to(args.corpus.resolve()):
        parser.error("Choose an output path that does not overwrite a corpus file")
    report = run_study(args.corpus, args.budget_bytes, required_ids=args.require_record)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
