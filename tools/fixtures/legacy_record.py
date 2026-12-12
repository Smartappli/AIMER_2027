"""Public, synthetic keys and content for the stored AIMERREC v1 interoperability vector."""

import hashlib
import json
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
from django.test import override_settings

from tools.fixtures.medical_kms import FixtureKMS, der
from website import record_keys

TENANT = "71"
OBJECT = f"hospitals/{TENANT}/00000000-0000-4000-8000-000000000001/synthetic.txt"
PLAINTEXT = b"AIMER synthetic v1 compatibility record.\n"
VECTOR = Path(__file__).with_name("medical-record-v1.aimer")


@contextmanager
def enrolled_test_keys(directory):
    """Recreate the disposable KMS keys in memory from labels dedicated to this vector."""
    entry = {"state": "active", "region": "eu-central-1"}
    keys = {}
    for role, key in (
        (
            "kem",
            mlkem.MLKEM768PrivateKey.from_seed_bytes(hashlib.sha512(b"AIMER test v1 KEM").digest()),
        ),
        (
            "sign",
            mldsa.MLDSA65PrivateKey.from_seed_bytes(
                hashlib.sha256(b"AIMER test v1 signature").digest()
            ),
        ),
    ):
        arn = f"arn:aws:kms:eu-central-1:000000000000:key/synthetic-{role}"
        entry[role] = arn
        entry[role + "_sha256"] = hashlib.sha256(der(key)).hexdigest()
        keys[arn] = key
    registry = Path(directory) / "legacy-vector-registry.json"
    registry.write_text(
        json.dumps({TENANT: {"active": "v1", "versions": {"v1": entry}}}), encoding="utf-8"
    )
    client = FixtureKMS(directory)
    with (
        patch.object(client, "private", side_effect=keys.__getitem__),
        patch.object(record_keys, "kms_client", return_value=client),
        override_settings(MEDICAL_KEYRING=str(registry)),
    ):
        yield
