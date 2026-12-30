"""Offline contracts between KeyService and the KMS model shipped with botocore.

From the repository root, after uv sync --locked --no-dev (or with --offline
if the dependencies are cached), run both suites without application settings:

    uv run --offline --no-sync python - <<'PY'
    import django, unittest
    from django.conf import settings
    settings.configure(SECRET_KEY="synthetic", INSTALLED_APPS=[])
    django.setup()
    unittest.main(module=None, argv=[
        "unittest", "-v", "website.test_record_keys", "website.test_record_keys_stubber"
    ])
    PY
"""

import os
import secrets
import tempfile
from pathlib import Path
from unittest.mock import patch

import boto3
from botocore.exceptions import ClientError, ParamValidationError
from botocore.httpsession import URLLib3Session
from botocore.stub import Stubber
from botocore.validate import validate_parameters
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey
from django.test import SimpleTestCase, override_settings

from tools.fixtures.medical_kms import FixtureKMS, der, provision

from . import record_keys

DOCUMENT = b"synthetic\x00document\xff"


class KMSStubberTests(SimpleTestCase):
    def setUp(self):
        # Keep credentials, profiles, custom models and metadata providers out of the test.
        with patch.dict(
            os.environ,
            {
                "AWS_EC2_METADATA_DISABLED": "true",
                "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
                "AWS_CONFIG_FILE": os.devnull,
            },
            clear=True,
        ):
            self.enterContext(
                patch.object(URLLib3Session, "send", side_effect=AssertionError("Unexpected HTTP"))
            )
            self.kms = boto3.Session(
                aws_access_key_id="synthetic",
                aws_secret_access_key=secrets.token_hex(20),
                region_name="eu-central-1",
            ).client("kms", endpoint_url="https://kms.invalid")
        self.addCleanup(self.kms.close)
        self.model = self.kms.meta.service_model
        self.stub = self.enterContext(Stubber(self.kms))
        self.addCleanup(self.stub.assert_no_pending_responses)

        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        registry = provision(root, ["42"])
        self.enterContext(override_settings(MEDICAL_KEYRING=str(registry)))
        factory = self.enterContext(patch.object(record_keys, "kms_client", return_value=self.kms))
        self.service = record_keys.KeyService("42")
        factory.assert_called_once_with("eu-central-1")
        self.kem = self.service.entry["kem"]
        self.sign = self.service.entry["sign"]
        # Read disposable keys only. All KMS requests go through the SDK.
        keys = FixtureKMS(root)
        self.kem_key = keys.private(self.kem)
        self.sign_key = keys.private(self.sign)

    def public_key(self, role, **changes):
        if role == "kem":
            response = {
                "KeyId": self.kem,
                "PublicKey": der(self.kem_key),
                "KeySpec": "ML_KEM_768",
                "KeyUsage": "ENCAPSULATE_DECAPSULATE",
                "EncapsulationAlgorithms": ["ML_KEM"],
            }
        else:
            response = {
                "KeyId": self.sign,
                "PublicKey": der(self.sign_key),
                "KeySpec": "ML_DSA_65",
                "KeyUsage": "SIGN_VERIFY",
                "SigningAlgorithms": ["ML_DSA_SHAKE_256"],
            }
        self.stub.add_response(
            "get_public_key", {**response, **changes}, expected_params={"KeyId": response["KeyId"]}
        )

    def decapsulate_params(self, ciphertext):
        return {
            "KeyId": self.kem,
            "EncapsulationAlgorithm": "ML_KEM",
            "SharedSecretCiphertextBlob": ciphertext,
        }

    def sign_params(self, message=DOCUMENT):
        return {
            "KeyId": self.sign,
            "Message": message,
            "MessageType": "RAW",
            "SigningAlgorithm": "ML_DSA_SHAKE_256",
        }

    def test_kms_service_model(self):
        # Stubber compares arguments but does not check every enum or maximum.
        self.assertEqual(self.model.api_version, "2014-11-01")
        public = self.model.operation_model("GetPublicKey")
        kem = self.model.operation_model("Decapsulate")
        sign = self.model.operation_model("Sign")
        self.assertEqual(set(public.input_shape.required_members), {"KeyId"})
        self.assertEqual(
            set(kem.input_shape.required_members),
            {"KeyId", "EncapsulationAlgorithm", "SharedSecretCiphertextBlob"},
        )
        self.assertEqual(
            set(sign.input_shape.required_members), {"KeyId", "Message", "SigningAlgorithm"}
        )
        fields = public.output_shape.members
        for spec in ("ML_KEM_768", "ML_DSA_65"):
            self.assertIn(spec, fields["KeySpec"].enum)
        for usage in ("ENCAPSULATE_DECAPSULATE", "SIGN_VERIFY"):
            self.assertIn(usage, fields["KeyUsage"].enum)
        for operation, name, value in (
            (kem, "EncapsulationAlgorithm", "ML_KEM"),
            (sign, "SigningAlgorithm", "ML_DSA_SHAKE_256"),
        ):
            self.assertIn(value, fields[name + "s"].member.enum)
            self.assertIn(value, operation.input_shape.members[name].enum)
            self.assertIn(value, operation.output_shape.members[name].enum)
        self.assertIn("RAW", sign.input_shape.members["MessageType"].enum)
        for shape, name, maximum in (
            (public.output_shape, "PublicKey", 8192),
            (kem.input_shape, "SharedSecretCiphertextBlob", 6144),
            (kem.output_shape, "SharedSecret", 4096),
            (sign.input_shape, "Message", 4096),
            (sign.output_shape, "Signature", 6144),
        ):
            with self.subTest(field=name):
                member = shape.members[name]
                self.assertEqual(member.type_name, "blob")
                self.assertEqual(member.metadata["min"], 1)
                self.assertEqual(member.metadata["max"], maximum)

    def test_sdk_rejects_malformed_requests_and_responses(self):
        for name, params in (
            ("GetPublicKey", {}),
            ("Decapsulate", {**self.decapsulate_params(b"x"), "SharedSecretCiphertextBlob": 1}),
            ("Sign", {**self.sign_params(), "Unknown": True}),
        ):
            with self.subTest(operation=name), self.assertRaises(ParamValidationError):
                validate_parameters(params, self.model.operation_model(name).input_shape)
        for method, response in (
            ("get_public_key", {"SigningAlgorithms": "ML_DSA_SHAKE_256"}),
            ("decapsulate", {"SharedSecret": 32}),
            ("sign", {"Signature": [1, 2]}),
        ):
            with self.subTest(method=method), self.assertRaises(ParamValidationError):
                self.stub.add_response(method, response)

    def test_ml_kem_768_round_trip(self):
        self.public_key("kem")
        ciphertext, secret = self.service.encapsulate()
        self.assertEqual(len(ciphertext), 1088)
        self.assertEqual(len(secret), 32)
        recovered = self.kem_key.decapsulate(ciphertext)
        for key_id in (self.kem, self.kem.rsplit("/", 1)[1]):
            with self.subTest(key_id=key_id):
                self.public_key("kem")
                self.stub.add_response(
                    "decapsulate",
                    {
                        "KeyId": key_id,
                        "SharedSecret": recovered,
                        "EncapsulationAlgorithm": "ML_KEM",
                    },
                    expected_params=self.decapsulate_params(ciphertext),
                )
                self.assertEqual(self.service.decapsulate(ciphertext), secret)

    def test_ml_dsa_65_raw_sign_and_local_verify(self):
        for document in (DOCUMENT, b"x" * 4096):
            with self.subTest(size=len(document)):
                signature = self.sign_key.sign(document)
                self.assertEqual(len(signature), 3309)
                self.public_key("sign")
                self.stub.add_response(
                    "sign",
                    {
                        "KeyId": self.sign,
                        "Signature": signature,
                        "SigningAlgorithm": "ML_DSA_SHAKE_256",
                    },
                    expected_params=self.sign_params(document),
                )
                self.assertEqual(self.service.sign(document), signature)
                self.public_key("sign")
                self.assertTrue(self.service.verify(document, signature))
                self.public_key("sign")
                self.assertFalse(self.service.verify(b"other document", signature))

    def test_untrusted_public_key_stops_before_private_operation(self):
        _, ciphertext = self.kem_key.public_key().encapsulate()
        for role, changes in (
            ("kem", {"KeySpec": "ML_KEM_512"}),
            ("kem", {"KeyId": self.sign}),
            ("kem", {"EncapsulationAlgorithms": []}),
            ("sign", {"KeyUsage": "ENCRYPT_DECRYPT"}),
            ("sign", {"SigningAlgorithms": ["ECDSA_SHA_256"]}),
            ("sign", {"PublicKey": der(MLDSA65PrivateKey.generate())}),
        ):
            with self.subTest(role=role, field=next(iter(changes))):
                self.public_key(role, **changes)
                with self.assertRaises(record_keys.UnavailableKey):
                    if role == "kem":
                        self.service.decapsulate(ciphertext)
                    else:
                        self.service.sign(DOCUMENT)
                self.stub.assert_no_pending_responses()

    def test_decapsulation_rejects_incomplete_or_inconsistent_responses(self):
        secret, ciphertext = self.kem_key.public_key().encapsulate()
        base = {"KeyId": self.kem, "EncapsulationAlgorithm": "ML_KEM"}
        for label, reply in (
            ("missing", base),
            ("short", {**base, "SharedSecret": secret[:-1]}),
            ("long", {**base, "SharedSecret": secret + b"x"}),
            ("other key", {**base, "SharedSecret": secret, "KeyId": self.sign}),
            ("no algorithm", {"KeyId": self.kem, "SharedSecret": secret}),
        ):
            with self.subTest(case=label):
                self.public_key("kem")
                self.stub.add_response(
                    "decapsulate", reply, expected_params=self.decapsulate_params(ciphertext)
                )
                with self.assertRaises(record_keys.UnavailableKey):
                    self.service.decapsulate(ciphertext)

    def test_sign_rejects_incomplete_or_inconsistent_responses(self):
        signature = self.sign_key.sign(DOCUMENT)
        base = {"KeyId": self.sign, "SigningAlgorithm": "ML_DSA_SHAKE_256"}
        for label, reply in (
            ("missing", base),
            ("short", {**base, "Signature": signature[:-1]}),
            ("other message", {**base, "Signature": self.sign_key.sign(b"other")}),
            ("other key", {**base, "Signature": signature, "KeyId": self.kem}),
            (
                "other algorithm",
                {**base, "Signature": signature, "SigningAlgorithm": "ECDSA_SHA_256"},
            ),
        ):
            with self.subTest(case=label):
                self.public_key("sign")
                self.stub.add_response("sign", reply, expected_params=self.sign_params())
                with self.assertRaises(record_keys.UnavailableKey):
                    self.service.sign(DOCUMENT)

    def test_access_denied_stops_at_public_key_lookup(self):
        # Common service errors need not appear in the operation's error_shapes.
        self.stub.add_client_error(
            "get_public_key",
            service_error_code="AccessDeniedException",
            http_status_code=403,
            expected_params={"KeyId": self.kem},
        )
        with self.assertRaises(ClientError) as raised:
            self.service.decapsulate(bytes(1088))
        self.assertEqual(raised.exception.operation_name, "GetPublicKey")
        self.assertEqual(raised.exception.response["Error"]["Code"], "AccessDeniedException")
        self.assertEqual(raised.exception.response["ResponseMetadata"]["HTTPStatusCode"], 403)

    def test_modeled_kms_errors_propagate(self):
        _, ciphertext = self.kem_key.public_key().encapsulate()
        # InvalidCiphertextException models a length mismatch, not altered bytes of valid length.
        short = ciphertext[:-1]
        for method, code, params, call, argument in (
            (
                "get_public_key",
                "NotFoundException",
                {"KeyId": self.sign},
                self.service.sign,
                DOCUMENT,
            ),
            (
                "decapsulate",
                "InvalidCiphertextException",
                self.decapsulate_params(short),
                self.service.decapsulate,
                short,
            ),
            ("sign", "DisabledException", self.sign_params(), self.service.sign, DOCUMENT),
            ("sign", "KMSInternalException", self.sign_params(), self.service.sign, DOCUMENT),
        ):
            with self.subTest(method=method, code=code):
                operation = self.kms.meta.method_to_api_mapping[method]
                errors = self.model.operation_model(operation).error_shapes
                self.assertIn(code, {error.error_code for error in errors})
                if method != "get_public_key":
                    self.public_key("kem" if method == "decapsulate" else "sign")
                status = 500 if code == "KMSInternalException" else 400
                self.stub.add_client_error(
                    method,
                    service_error_code=code,
                    http_status_code=status,
                    expected_params=params,
                    modeled_fields={"message": "synthetic"},
                )
                with self.assertRaises(getattr(self.kms.exceptions, code)) as raised:
                    call(argument)
                self.assertEqual(raised.exception.operation_name, operation)
                response = raised.exception.response
                self.assertEqual(response["Error"]["Code"], code)
                self.assertEqual(response["ResponseMetadata"]["HTTPStatusCode"], status)
                self.stub.assert_no_pending_responses()
