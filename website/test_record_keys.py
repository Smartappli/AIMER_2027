import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from tools.fixtures.medical_kms import FixtureKMS, provision

from . import record_keys


class KMSContractTests(SimpleTestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        registry = provision(root, ["42"])
        self.kms = FixtureKMS(root)
        self.enterContext(override_settings(MEDICAL_KEYRING=str(registry)))
        self.enterContext(patch.object(record_keys, "kms_client", return_value=self.kms))
        self.service = record_keys.KeyService("42")

    def test_public_key_usage_and_algorithm_are_checked_before_private_operations(self):
        for role, operation, field, algorithm in (
            ("kem", "decapsulate", "EncapsulationAlgorithms", "ML_KEM"),
            ("sign", "sign", "SigningAlgorithms", "ML_DSA_SHAKE_256"),
        ):
            expected = self.kms.get_public_key(KeyId=self.service.entry[role])
            for name, value in (
                ("KeyUsage", "ENCRYPT_DECRYPT"),
                (field, ["unknown"]),
                (field, algorithm),
                (field, None),
            ):
                reply = expected.copy()
                if value is None:
                    del reply[name]
                else:
                    reply[name] = value
                with (
                    self.subTest(role=role, field=name, value=value),
                    patch.object(self.kms, "get_public_key", return_value=reply),
                    patch.object(self.kms, operation) as private_operation,
                ):
                    with self.assertRaises(record_keys.UnavailableKey):
                        getattr(self.service, operation)(b"synthetic")
                    private_operation.assert_not_called()

    def test_decapsulation_accepts_only_the_enrolled_key_and_a_32_byte_secret(self):
        arn = self.service.entry["kem"]
        secret, ciphertext = self.kms.private(arn).public_key().encapsulate()
        self.assertEqual(self.service.decapsulate(ciphertext), secret)
        reply = {
            "KeyId": arn.rsplit("/", 1)[1],
            "EncapsulationAlgorithm": "ML_KEM",
            "SharedSecret": secret,
        }
        with patch.object(self.kms, "decapsulate", return_value=reply):
            self.assertEqual(self.service.decapsulate(ciphertext), secret)
        for fields in (
            {"KeyId": arn.replace(":000000000000:", ":111111111111:")},
            {"KeyId": "different-key-id"},
            {"EncapsulationAlgorithm": "unknown"},
            {"SharedSecret": bytes(31)},
            {"SharedSecret": "x" * 32},
        ):
            with (
                self.subTest(field=next(iter(fields))),
                patch.object(self.kms, "decapsulate", return_value={**reply, **fields}),
                self.assertRaises(record_keys.UnavailableKey),
            ):
                self.service.decapsulate(ciphertext)

    def test_signature_response_checks_the_arn_algorithm_and_signature_bytes(self):
        arn = self.service.entry["sign"]
        message = b"synthetic document"
        signature = self.service.sign(message)
        self.kms.private(arn).public_key().verify(signature, message)
        reply = {"KeyId": arn, "SigningAlgorithm": "ML_DSA_SHAKE_256", "Signature": signature}
        for fields in (
            {"KeyId": arn.rsplit("/", 1)[1]},
            {"SigningAlgorithm": "unknown"},
            {"Signature": signature[:-1]},
            {"Signature": "x" * len(signature)},
        ):
            with (
                self.subTest(field=next(iter(fields))),
                patch.object(self.kms, "sign", return_value={**reply, **fields}),
                self.assertRaises(record_keys.UnavailableKey),
            ):
                self.service.sign(message)
