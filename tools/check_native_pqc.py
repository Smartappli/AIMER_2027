"""Exercise the medical-record algorithms across cryptography and the pinned liboqs."""

import hmac
import os
import unittest
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem

KEM = "ML-KEM-768"
SIGN = "ML-DSA-65"


def oqs_backend():
    # The bindings can install liboqs on import. Use the prebuilt test reference.
    prefix = os.environ.get("OQS_INSTALL_PATH")
    if not prefix or not any(
        (Path(prefix) / name).is_file()
        for name in ("lib/liboqs.so", "lib/liboqs.dylib", "bin/oqs.dll")
    ):
        raise RuntimeError("Set OQS_INSTALL_PATH to the pinned liboqs interoperability build")
    import oqs

    return oqs


class NativeMedicalCryptographyTests(unittest.TestCase):
    def test_pinned_backend(self):
        self.assertEqual(oqs_backend().oqs_version(), "0.16.0")

    def test_encapsulation(self):
        oqs = oqs_backend()
        recipient = mlkem.MLKEM768PrivateKey.generate()
        with oqs.KeyEncapsulation(KEM) as reference:
            ciphertext, secret = reference.encap_secret(recipient.public_key().public_bytes_raw())
            self.assertEqual(len(secret), 32)
            self.assertTrue(hmac.compare_digest(recipient.decapsulate(ciphertext), secret))
            peer = mlkem.MLKEM768PublicKey.from_public_bytes(reference.generate_keypair())
            secret, ciphertext = peer.encapsulate()
            self.assertTrue(hmac.compare_digest(reference.decap_secret(ciphertext), secret))

    def test_signature(self):
        oqs = oqs_backend()
        message = b"synthetic record"
        signer = mldsa.MLDSA65PrivateKey.generate()
        with oqs.Signature(SIGN) as reference:
            signature = signer.sign(message)
            public_key = signer.public_key().public_bytes_raw()
            self.assertTrue(reference.verify(message, signature, public_key))
            self.assertFalse(reference.verify(b"changed record", signature, public_key))
            verifier = mldsa.MLDSA65PublicKey.from_public_bytes(reference.generate_keypair())
            verifier.verify(reference.sign(message), message)
