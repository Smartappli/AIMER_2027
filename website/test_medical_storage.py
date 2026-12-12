import io
import json
import os
import tarfile
import tempfile
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock, patch
from uuid import uuid4

from asgiref.sync import async_to_sync
from cryptography.exceptions import InvalidTag
from django.contrib.auth.hashers import identify_hasher, make_password
from django.core.management import call_command
from django.core.management.base import CommandError
from django.http import StreamingHttpResponse
from django.test import Client as Browser
from django.test import override_settings

from tools.fixtures import legacy_record
from tools.fixtures.medical_kms import FixtureKMS, provision

from . import envelope, medical_storage, record_keys
from .management.commands.site_dataset import restore_files
from .models import RecordAccess
from .tests import HospitalFixtures


@override_settings(
    MEDICAL_GATEWAY_SECRET="fixture-secret-for-synthetic-test-data-only",
    MEDICAL_GATEWAY_URL="http://localhost",
)
class MedicalRecordsTests(HospitalFixtures):
    def test_record_limits_gateway_routes_and_key_configuration(self):
        from django.core.exceptions import ImproperlyConfigured
        from django.urls import resolve

        from AIMER2027 import gateway_settings

        from .record_keys import unb64

        self.assertIs(
            resolve(medical_storage.ROUTE, urlconf=gateway_settings.ROOT_URLCONF).func,
            medical_storage.gateway,
        )
        with override_settings(MEDICAL_KEYRING=""), self.assertRaises(ImproperlyConfigured):
            record_keys.KeyService(self.tenant)
        with self.assertRaises(ValueError):
            envelope.identity("../wrong")
        with self.assertRaises(ValueError):
            unb64("YQ==", 12)
        with self.assertRaises(ValueError):
            self.objects.generate_presigned_url(
                "get_object", Params={"Bucket": "other", "Key": self.key}, ExpiresIn=3600
            )
        with patch.object(envelope, "MAX_BYTES", 2):
            with self.assertRaises(ValueError):
                self.objects.upload_fileobj(io.BytesIO(b"too long"), self.bucket, self.key)
        with (
            patch.object(record_keys.KeyService, "sign", return_value=b"short"),
            self.assertRaises(ValueError),
        ):
            self.objects.upload_fileobj(io.BytesIO(b"test"), self.bucket, self.key)
        self.objects.upload_fileobj(io.BytesIO(b"size"), self.bucket, self.key)
        with patch.object(envelope, "MAX_BYTES", 2), self.assertRaises(ValueError):
            self.read(self.key)

    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tenant = str(self.alpha.pk)
        self.key = f"hospitals/{self.tenant}/{uuid4()}/{uuid4().hex}.png"
        self.registry = provision(self.root, [self.tenant, str(self.gamma.pk)])
        self.enterContext(override_settings(MEDICAL_KEYRING=str(self.registry)))
        self.enterContext(
            patch.object(record_keys, "kms_client", return_value=FixtureKMS(self.root))
        )
        self.raw = MagicMock()
        self.objects = medical_storage.MedicalStorage(self.raw, "test:alpha")
        self.data: dict[str, bytes] = {}
        self.raw.upload_fileobj.side_effect = lambda body, bucket, key: self.data.update(
            {key: body.read()}
        )
        self.raw.get_object.side_effect = lambda **kw: {
            "Body": io.BytesIO(self.data[kw["Key"]]),
            "ETag": '"original"',
        }
        self.enterContext(patch("website.storage.client", return_value=self.objects))
        self.bucket = "aimer-imaging"

    def read(self, key):
        with self.objects.get_object(Bucket=self.bucket, Key=key)["Body"] as body:
            return body.read()

    def test_reads_archived_v1_record(self):
        self.data[legacy_record.OBJECT] = legacy_record.VECTOR.read_bytes()
        with legacy_record.enrolled_test_keys(self.root):
            self.assertEqual(self.read(legacy_record.OBJECT), legacy_record.PLAINTEXT)

    def test_only_a_signature_for_the_current_document_can_be_published(self):
        source = b"synthetic annotation"
        signer = record_keys.KeyService(self.tenant)
        unrelated_signature = signer.sign(b"unrelated synthetic document")
        self.assertEqual(len(unrelated_signature), record_keys.SIG_BYTES)
        with (
            patch.object(
                signer.kms,
                "sign",
                return_value={
                    "KeyId": signer.entry["sign"],
                    "SigningAlgorithm": "ML_DSA_SHAKE_256",
                    "Signature": unrelated_signature,
                },
            ),
            self.assertRaises(record_keys.UnavailableKey),
        ):
            self.objects.upload_fileobj(io.BytesIO(source), self.bucket, self.key)
        self.raw.upload_fileobj.assert_not_called()
        self.objects.upload_fileobj(io.BytesIO(source), self.bucket, self.key)
        self.raw.upload_fileobj.assert_called_once()
        self.assertEqual(self.read(self.key), source)

    def test_institution_local_dataset_recovery(self):
        source = self.root / "hospital"
        source.mkdir()
        (source / "mask.png").write_bytes(b"synthetic annotation")
        asset = str(uuid4())
        encrypted = self.root / "dataset.aimer"
        restored = self.root / "restored"

        def pack(action, src, dst):
            call_command(
                "site_dataset", action, self.tenant, asset, str(src), str(dst), stdout=io.StringIO()
            )

        with self.assertRaises(CommandError):
            pack("seal", source, source / "nested")
        pack("seal", source, encrypted)
        self.assertNotIn(b"synthetic annotation", encrypted.read_bytes())
        pack("open", encrypted, restored)
        self.assertEqual((restored / "mask.png").read_bytes(), b"synthetic annotation")
        with self.assertRaises(CommandError):
            pack("open", encrypted, restored)

    def test_restore_accepts_an_alias_for_the_private_staging_directory(self):
        source = self.root / "annotation.txt"
        source.write_bytes(b"synthetic annotation")
        stage = self.root / "stage"
        (stage / "child").mkdir(parents=True)
        with io.BytesIO() as data:
            with tarfile.open(fileobj=data, mode="w") as archive:
                archive.add(source, arcname="annotation.txt")
            data.seek(0)
            with tarfile.open(fileobj=data, mode="r:") as archive:
                restore_files(archive, stage / "child" / "..")
        self.assertEqual((stage / "annotation.txt").read_bytes(), source.read_bytes())

    def test_external_domain_defaults_and_enrollment_fail_closed(self):
        import runpy

        environment = {
            "TENANT_USERS_DOMAIN": "research.example.test",
            "DJANGO_DEBUG": "0",
            "DJANGO_SECRET_KEY": "x" * 64,
        }
        with patch.dict(os.environ, environment):
            settings = runpy.run_module("AIMER2027.settings")
            self.assertTrue(settings["SESSION_COOKIE_SECURE"] and settings["SECURE_SSL_REDIRECT"])
            self.assertTrue(settings["MAILERS"]["default"]["OPTIONS"]["use_tls"])
            with patch.dict(os.environ, {"DJANGO_DEBUG": "1"}), self.assertRaises(RuntimeError):
                runpy.run_module("AIMER2027.settings")
            with (
                patch.dict(os.environ, {"DJANGO_SECRET_KEY": "local-development-only"}),
                self.assertRaises(RuntimeError),
            ):
                runpy.run_module("AIMER2027.settings")
            with (
                patch.dict(
                    os.environ, {"HOSPITAL_WORKER_TOKENS": '{"alpha":"same","beta":"same"}'}
                ),
                self.assertRaises(RuntimeError),
            ):
                runpy.run_module("AIMER2027.settings")

    def test_roundtrip_tamper_cross_tenant_and_audit(self):
        clear = b"synthetic-image" * 160000
        self.objects.upload_fileobj(io.BytesIO(clear), self.bucket, self.key)
        original = self.data[self.key]
        self.assertTrue(original.startswith(envelope.MAGIC))
        self.assertNotIn(clear[:2048], original)
        self.assertEqual(self.read(self.key), clear)
        self.objects.upload_fileobj(io.BytesIO(clear), self.bucket, self.key)
        self.assertNotEqual(original, self.data[self.key])
        for offset in (-1, -record_keys.SIG_BYTES - 1, -record_keys.SIG_BYTES - 17):
            changed = bytearray(original)
            changed[offset] ^= 1
            self.data[self.key] = bytes(changed)
            with self.assertRaises((ValueError, InvalidTag)):
                self.read(self.key)
        for broken in (b"plaintext", envelope.MAGIC + b"\xff" * 4, original[:-3300]):
            self.data[self.key] = broken
            with self.assertRaises((ValueError, InvalidTag)):
                self.read(self.key)
        other = self.key.replace("/" + self.tenant + "/", f"/{self.gamma.pk}/", 1)
        self.data[other] = original
        with self.assertRaises(ValueError):
            self.read(other)
        self.assertTrue(RecordAccess.objects.filter(actor="test:alpha", outcome="failed").exists())
        self.assertFalse(RecordAccess.objects.filter(object_digest__contains="png").exists())

    def test_wrapped_key_and_authenticated_header_are_checked_before_read(self):
        self.objects.upload_fileobj(io.BytesIO(b"synthetic-image"), self.bucket, self.key)
        original = self.data[self.key]
        prefix_end = len(envelope.MAGIC) + 4
        header_end = prefix_end + int.from_bytes(original[len(envelope.MAGIC) : prefix_end])
        header = json.loads(original[prefix_end:header_end])
        for field in ("dek", "nonce", "salt", "wrap_nonce"):
            altered = dict(header)
            value = header[field]
            altered[field] = ("A" if value[0] != "A" else "B") + value[1:]
            self.data[self.key] = (
                original[:prefix_end] + envelope.encoded(altered) + original[header_end:]
            )
            with self.subTest(field=field), self.assertRaises(InvalidTag):
                self.objects.get_object(Bucket=self.bucket, Key=self.key)
        self.assertEqual(
            RecordAccess.objects.filter(
                actor="test:alpha", operation="read", outcome="failed"
            ).count(),
            4,
        )

    @override_settings(
        ROOT_URLCONF="AIMER2027.gateway_urls",
        MIDDLEWARE=["django.middleware.security.SecurityMiddleware"],
    )
    def test_authenticated_capability_and_private_response(self):
        from django.conf import settings

        browser = Browser(HTTP_HOST="localhost")
        params = {"Key": self.key, "Bucket": settings.OBJECT_BUCKET}

        def grant(action):
            return self.objects.generate_presigned_url(action, Params=params, ExpiresIn=3600).split(
                "#aimer="
            )[1]

        put = grant("put_object")
        path = medical_storage.ROUTE
        self.assertEqual(browser.get(path).status_code, 403)
        self.assertEqual(
            browser.get(path, HTTP_AUTHORIZATION="AIMER-Object invalid").status_code, 403
        )
        self.assertEqual(
            browser.get(path, HTTP_AUTHORIZATION="AIMER-Object " + put).status_code, 403
        )
        response = browser.put(
            path,
            b"synthetic",
            content_type="application/octet-stream",
            HTTP_AUTHORIZATION="AIMER-Object " + put,
        )
        self.assertEqual(response.status_code, 204)
        self.assertIn("no-store", response["Cache-Control"].split(", "))
        kwargs = {"HTTP_AUTHORIZATION": "AIMER-Object " + grant("get_object")}
        response = browser.get(path, **kwargs)
        self.assertTrue(response.streaming)
        self.assertIn("no-store", response["Cache-Control"].split(", "))

        async def collect():
            return b"".join([part async for part in cast(StreamingHttpResponse, response)])

        self.assertEqual(async_to_sync(collect)(), b"synthetic")
        self.data[self.key] = b"broken"
        self.assertEqual(browser.get(path, **kwargs).status_code, 503)
        self.assertTrue(RecordAccess.objects.filter(outcome="denied").exists())
        with override_settings(MEDICAL_GATEWAY_SECRET=""), self.assertRaises(Exception):
            grant("get_object")

    def test_rotation_revocation_recovery_and_pinned_key_substitution(self):
        self.objects.upload_fileobj(io.BytesIO(b"fixture"), self.bucket, self.key)
        old = self.data[self.key]
        provision(self.root, [self.tenant], "v2")
        self.assertEqual(self.read(self.key), b"fixture")
        self.raw.get_bucket_versioning.return_value = {"Status": "Enabled"}

        def write(**kwargs):
            self.assertEqual(kwargs["IfMatch"], '"original"')
            self.data[self.key] = kwargs["Body"].read()

        self.raw.put_object.side_effect = write
        call_command("seal_medical_record", self.key, stdout=io.StringIO())
        current = self.data[self.key]
        self.assertNotEqual(current, old)
        self.assertEqual(self.read(self.key), b"fixture")
        ring = json.loads(self.registry.read_text())
        ring[self.tenant]["versions"]["v1"]["state"] = "revoked"
        self.registry.write_text(json.dumps(ring))
        self.data[self.key] = old
        with self.assertRaises(record_keys.UnavailableKey):
            self.read(self.key)
        self.data[self.key] = current
        self.assertEqual(self.read(self.key), b"fixture")
        config = ring[self.tenant]["versions"]["v2"]
        config["kem_sha256"] = ring[self.tenant]["versions"]["v1"]["kem_sha256"]
        self.registry.write_text(json.dumps(ring))
        with self.assertRaises(record_keys.UnavailableKey):
            self.read(self.key)

    def test_inventory_migration_and_argon2id(self):
        import hashlib

        from django.conf import settings

        with override_settings(
            PASSWORD_HASHERS=[
                "django.contrib.auth.hashers.Argon2PasswordHasher",
                "django.contrib.auth.hashers.PBKDF2PasswordHasher",
            ]
        ):
            self.assertIn("argon2id", make_password("synthetic-value"))
            self.assertEqual(identify_hasher(make_password("synthetic-value")).algorithm, "argon2")
        self.data[self.key] = b"legacy fixture"
        self.raw.get_bucket_versioning.return_value = {}
        with self.assertRaises(CommandError):
            call_command("seal_medical_record", self.key)
        self.raw.get_bucket_versioning.return_value = {"Status": "Enabled"}
        with self.assertRaises(CommandError):
            call_command("seal_medical_record", self.key, legacy_sha256="wrong")
        self.raw.put_object.side_effect = lambda **kw: self.data.update(
            {self.key: kw["Body"].read()}
        )
        call_command(
            "seal_medical_record",
            self.key,
            legacy_sha256=hashlib.sha256(b"legacy fixture").hexdigest(),
            stdout=io.StringIO(),
        )
        self.assertEqual(self.read(self.key), b"legacy fixture")
        for method in ("head_bucket", "create_bucket", "head_object", "delete_objects"):
            getattr(self.objects, method)(Bucket=settings.OBJECT_BUCKET)
            getattr(self.raw, method).assert_called_once()
        with self.assertRaises(ValueError):
            self.objects.copy_object(
                Bucket=self.bucket, Key=self.key, CopySource={"Bucket": "other", "Key": self.key}
            )
        self.objects.copy_object(
            Bucket=self.bucket, Key=self.key, CopySource={"Bucket": self.bucket, "Key": self.key}
        )
