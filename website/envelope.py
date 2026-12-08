"""Authenticated streaming envelope for RustFS medical records, format version 1."""

import hashlib
import json
import os
import re

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .record_keys import SIG_BYTES, KeyService, b64, unb64

MAGIC = b"AIMERREC\x01"
CHUNK = 1024 * 1024
MAX_BYTES = 2**36 - 32
DOMAIN = b"AIMER medical document signature v1\x00"


def identity(key):
    match = re.fullmatch(
        r"hospitals/([1-9][0-9]*)/([a-f0-9-]{36})/(?:((?:results|checkpoints))/)?([a-zA-Z0-9.-]+)",
        key,
    )
    if not match:
        raise ValueError("Invalid medical record identifier")
    tenant, job, role, name = match.groups()
    # Portal-side immutable copies of one attempt retain the original authenticated identity.
    role = "output" if role else "input"
    return tenant, f"{tenant}/{job}/{role}/{name}"


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "ascii"
    )


def wrapping_key(secret, salt, context):
    return HKDF(
        algorithm=hashes.SHA384(), length=32, salt=salt, info=b"AIMER DEK v1\x00" + context
    ).derive(secret)


def seal(key, src, dest):
    tenant, scope = identity(key)
    service = KeyService(tenant)
    encapsulated, secret = service.encapsulate()
    salt, wrap_nonce, nonce, dek = os.urandom(48), os.urandom(12), os.urandom(12), os.urandom(32)
    attrs = {
        "scope": scope,
        "version": service.version,
        "kem": b64(encapsulated),
        "salt": b64(salt),
        "wrap_nonce": b64(wrap_nonce),
        "nonce": b64(nonce),
    }
    binding = encoded(attrs)
    header = encoded(
        {
            **attrs,
            "dek": b64(
                AESGCM(wrapping_key(secret, salt, binding)).encrypt(wrap_nonce, dek, binding)
            ),
        }
    )
    prefix = MAGIC + len(header).to_bytes(4) + header
    cipher = Cipher(algorithms.AES(dek), modes.GCM(nonce)).encryptor()
    cipher.authenticate_additional_data(prefix)
    digest = hashlib.sha384(prefix)
    dest.write(prefix)
    size = 0
    while block := src.read(CHUNK):
        size += len(block)
        if size > MAX_BYTES:
            raise ValueError("AES-GCM record size limit exceeded")
        ciphertext = cipher.update(block)
        dest.write(ciphertext)
        digest.update(ciphertext)
    cipher.finalize()
    dest.write(cipher.tag)
    digest.update(cipher.tag)
    signature = service.sign(DOMAIN + digest.digest())
    if len(signature) != SIG_BYTES:
        raise ValueError("Invalid signature length")
    dest.write(signature)


def unseal(key, src, dest):
    """The caller owns a private temporary destination and publishes it only after this returns."""
    tenant, scope = identity(key)
    if src.read(len(MAGIC)) != MAGIC:
        raise ValueError("Unknown or unencrypted medical record")
    length = src.read(4)
    header_size = int.from_bytes(length)
    if len(length) != 4 or not 1 <= header_size <= 8192:
        raise ValueError("Invalid envelope header")
    header = src.read(header_size)
    attrs = json.loads(header)
    if (
        set(attrs) != {"scope", "version", "kem", "salt", "wrap_nonce", "nonce", "dek"}
        or attrs["scope"] != scope
    ):
        raise ValueError("Envelope identity mismatch")
    service = KeyService(tenant, attrs["version"])
    wrapped = unb64(attrs.pop("dek"), 48)
    binding = encoded(attrs)
    kek = wrapping_key(
        service.decapsulate(unb64(attrs["kem"], 1088)), unb64(attrs["salt"], 48), binding
    )
    dek = AESGCM(kek).decrypt(unb64(attrs["wrap_nonce"], 12), wrapped, binding)
    cipher = Cipher(algorithms.AES(dek), modes.GCM(unb64(attrs["nonce"], 12))).decryptor()
    prefix = MAGIC + length + header
    cipher.authenticate_additional_data(prefix)
    digest = hashlib.sha384(prefix)
    tail = b""
    size = 0
    trailer = 16 + SIG_BYTES
    while block := src.read(CHUNK):
        tail += block
        if len(tail) > trailer:
            data, tail = tail[:-trailer], tail[-trailer:]
            size += len(data)
            if size > MAX_BYTES:
                raise ValueError("AES-GCM record size limit exceeded")
            digest.update(data)
            dest.write(cipher.update(data))
    if len(tail) != trailer:
        raise ValueError("Incomplete encrypted record")
    tag, signature = tail[:16], tail[16:]
    cipher.finalize_with_tag(tag)
    digest.update(tag)
    if not service.verify(DOMAIN + digest.digest(), signature):
        raise ValueError("Medical document signature verification failed")
