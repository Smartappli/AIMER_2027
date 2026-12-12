"""Pinned institutional public keys and non-exportable AWS KMS private PQ keys."""

import base64
import hashlib
import hmac
import json
import os
import re
from pathlib import Path

import boto3
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PublicKey
from cryptography.hazmat.primitives.serialization import load_der_public_key
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

KEM = "ML-KEM-768"
SIGN = "ML-DSA-65"
SIG_BYTES = 3309
KMS_KEM_ALGORITHM = "ML_KEM"
KMS_SIGN_ALGORITHM = "ML_DSA_SHAKE_256"


class UnavailableKey(ValueError):
    pass


def public_bytes(client, entry, role):
    arn = entry[role]
    if not re.fullmatch(r"arn:[\w-]+:kms:[a-z0-9-]+:\d{12}:key/[\w-]+", arn):
        raise UnavailableKey("An immutable KMS key ARN is required")
    response = client.get_public_key(KeyId=arn)
    kind: type[MLKEM768PublicKey | MLDSA65PublicKey]
    if role == "kem":
        spec, kind, usage = "ML_KEM_768", MLKEM768PublicKey, "ENCAPSULATE_DECAPSULATE"
        supported, expected = response.get("EncapsulationAlgorithms"), KMS_KEM_ALGORITHM
    else:
        spec, kind, usage = "ML_DSA_65", MLDSA65PublicKey, "SIGN_VERIFY"
        supported, expected = response.get("SigningAlgorithms"), KMS_SIGN_ALGORITHM
    spki = response.get("PublicKey")
    if (
        response.get("KeyId") != arn
        or response.get("KeySpec") != spec
        or response.get("KeyUsage") != usage
        or not isinstance(supported, list)
        or expected not in supported
        or not isinstance(spki, bytes)
        or not hmac.compare_digest(hashlib.sha256(spki).hexdigest(), entry[role + "_sha256"])
    ):
        raise UnavailableKey("KMS public key authentication failed")
    key = load_der_public_key(spki)
    if not isinstance(key, kind):
        raise UnavailableKey("Unexpected public key algorithm")
    return key.public_bytes_raw()


def oqs_backend():
    # liboqs-python can download native code on import. Require a preinstalled backend.
    prefix = os.environ.get("OQS_INSTALL_PATH")
    if not prefix or not any(
        (Path(prefix) / name).is_file()
        for name in ("lib/liboqs.so", "lib/liboqs.dylib", "bin/oqs.dll")
    ):
        raise ImproperlyConfigured("Install the pinned native liboqs and set OQS_INSTALL_PATH")
    import oqs  # type: ignore[import-untyped]  # Upstream bindings have no type stubs.

    return oqs


def kms_client(region):
    return boto3.client("kms", region_name=region)


class KeyService:
    def __init__(self, tenant, version=None):
        if not settings.MEDICAL_KEYRING:
            raise ImproperlyConfigured("Mount the institutional medical key registry")
        ring = json.loads(Path(settings.MEDICAL_KEYRING).read_text(encoding="utf-8"))[tenant]
        self.version = version if version is not None else ring["active"]
        self.entry = ring["versions"][self.version]
        allowed = {"active", "retired"} if version is not None else {"active"}
        if self.entry["state"] not in allowed:
            raise UnavailableKey("Institutional key unavailable")
        self.kms = kms_client(self.entry["region"])

    def encapsulate(self):
        oqs = oqs_backend()
        key = public_bytes(self.kms, self.entry, "kem")
        with oqs.KeyEncapsulation(KEM) as kem:
            return kem.encap_secret(key)

    def decapsulate(self, ciphertext):
        public_bytes(self.kms, self.entry, "kem")
        arn = self.entry["kem"]
        response = self.kms.decapsulate(
            KeyId=arn,
            EncapsulationAlgorithm=KMS_KEM_ALGORITHM,
            SharedSecretCiphertextBlob=ciphertext,
        )
        secret = response.get("SharedSecret")
        if (
            response.get("KeyId") not in (arn, arn.rsplit("/", 1)[1])
            or response.get("EncapsulationAlgorithm") != KMS_KEM_ALGORITHM
            or not isinstance(secret, bytes)
            or len(secret) != 32
        ):
            raise UnavailableKey("Unexpected KMS decapsulation response")
        return secret

    def sign(self, document):
        public_bytes(self.kms, self.entry, "sign")
        response = self.kms.sign(
            KeyId=self.entry["sign"],
            Message=document,
            MessageType="RAW",
            SigningAlgorithm=KMS_SIGN_ALGORITHM,
        )
        signature = response.get("Signature")
        if (
            response.get("KeyId") != self.entry["sign"]
            or response.get("SigningAlgorithm") != KMS_SIGN_ALGORITHM
            or not isinstance(signature, bytes)
            or len(signature) != SIG_BYTES
        ):
            raise UnavailableKey("Unexpected KMS signing response")
        return signature

    def verify(self, document, signature):
        oqs = oqs_backend()
        key = public_bytes(self.kms, self.entry, "sign")
        with oqs.Signature(SIGN) as algorithm:
            return len(signature) == SIG_BYTES and algorithm.verify(document, signature, key)


def b64(data):
    return base64.b64encode(data).decode("ascii")


def unb64(value, size):
    decoded = base64.b64decode(value, validate=True)
    if len(decoded) != size:
        raise ValueError("Invalid envelope field")
    return decoded
