"""Exercise the medical-record algorithms against the installed native backend."""

import hmac
import unittest

from website.record_keys import KEM, SIGN, oqs_backend


class NativeMedicalCryptographyTests(unittest.TestCase):
    def test_pinned_backend(self):
        self.assertEqual(oqs_backend().oqs_version(), "0.16.0")

    def test_encapsulation(self):
        oqs = oqs_backend()
        with oqs.KeyEncapsulation(KEM) as hospital, oqs.KeyEncapsulation(KEM) as sender:
            ciphertext, shared_secret = sender.encap_secret(hospital.generate_keypair())
            self.assertEqual(len(shared_secret), 32)
            self.assertTrue(hmac.compare_digest(hospital.decap_secret(ciphertext), shared_secret))

    def test_signature(self):
        oqs = oqs_backend()
        with oqs.Signature(SIGN) as hospital, oqs.Signature(SIGN) as verifier:
            public_key = hospital.generate_keypair()
            signature = hospital.sign(b"synthetic record")
            self.assertTrue(verifier.verify(b"synthetic record", signature, public_key))
            self.assertFalse(verifier.verify(b"changed record", signature, public_key))
