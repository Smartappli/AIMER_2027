"""Disposable KMS contract fixture using real FIPS 203 and FIPS 204 algorithms."""

import hashlib
import json
from pathlib import Path
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem


def provision(directory, tenants, version="v1"):
    root = Path(directory)
    root.mkdir(exist_ok=True, parents=True)
    file = root / "registry.json"
    registry = json.loads(file.read_text()) if file.exists() else {}
    for tenant in tenants:
        entry = {"state": "active", "region": "eu-central-1"}
        ring = registry.setdefault(str(tenant), {"versions": {}})
        if previous := ring.get("active"):
            ring["versions"][previous]["state"] = "retired"
        for role, kind in (("kem", mlkem.MLKEM768PrivateKey), ("sign", mldsa.MLDSA65PrivateKey)):
            key = kind.generate()
            uid = str(uuid4())
            (root / uid).write_bytes(
                key.private_bytes(
                    serialization.Encoding.DER,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            entry[role] = "arn:aws:kms:eu-central-1:000000000000:key/" + uid
            entry[role + "_sha256"] = hashlib.sha256(der(key)).hexdigest()
        ring["versions"][version] = entry
        ring["active"] = version
    file.write_text(json.dumps(registry), encoding="utf-8")
    return file


def der(private):
    return private.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )


class FixtureKMS:
    def __init__(self, root):
        self.root = Path(root)

    def private(self, arn):
        return serialization.load_der_private_key(
            (self.root / arn.rsplit("/", 1)[1]).read_bytes(), None
        )

    def get_public_key(self, *, KeyId):
        key = self.private(KeyId)
        data = {"KeyId": KeyId, "PublicKey": der(key)}
        if isinstance(key, mlkem.MLKEM768PrivateKey):
            return {
                **data,
                "KeySpec": "ML_KEM_768",
                "KeyUsage": "ENCAPSULATE_DECAPSULATE",
                "EncapsulationAlgorithms": ["ML_KEM"],
            }
        return {
            **data,
            "KeySpec": "ML_DSA_65",
            "KeyUsage": "SIGN_VERIFY",
            "SigningAlgorithms": ["ML_DSA_SHAKE_256"],
        }

    def decapsulate(self, *, KeyId, EncapsulationAlgorithm, SharedSecretCiphertextBlob):
        assert EncapsulationAlgorithm == "ML_KEM"
        return {
            "KeyId": KeyId,
            "EncapsulationAlgorithm": EncapsulationAlgorithm,
            "SharedSecret": self.private(KeyId).decapsulate(SharedSecretCiphertextBlob),
        }

    def sign(self, *, KeyId, SigningAlgorithm, MessageType, Message):
        assert (SigningAlgorithm, MessageType) == ("ML_DSA_SHAKE_256", "RAW")
        return {
            "KeyId": KeyId,
            "SigningAlgorithm": SigningAlgorithm,
            "Signature": self.private(KeyId).sign(Message),
        }


class PortablePublicOperations:
    """Independent public-key implementation for Windows tests without the native library."""

    class KeyEncapsulation:
        def __init__(self, name):
            assert name == "ML-KEM-768"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def encap_secret(self, raw):
            secret, ct = mlkem.MLKEM768PublicKey.from_public_bytes(raw).encapsulate()
            return ct, secret

    class Signature:
        def __init__(self, name):
            assert name == "ML-DSA-65"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def verify(self, message, signature, raw):
            try:
                mldsa.MLDSA65PublicKey.from_public_bytes(raw).verify(signature, message)
                return True
            except InvalidSignature:
                return False
