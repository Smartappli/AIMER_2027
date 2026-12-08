import io
import json
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from asgiref.sync import async_to_sync
from botocore.exceptions import ClientError
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client as Browser
from django.test import override_settings
from django.utils import timezone

from . import jobs, storage
from .models import ImagingJob
from .tests import HospitalFixtures

make_object_client = storage.client


@override_settings(WORKER_TOKENS={"alpha": "first", "beta": "second", "gamma": "third"})
class WorkshopTests(HospitalFixtures):
    def setUp(self):
        super().setUp()
        self.owner = self.login(self.alice, "alpha.localhost")
        self.second = self.login(self.bob, "beta.localhost")
        self.store = MagicMock()
        self.store.generate_presigned_url.side_effect = lambda method, Params, ExpiresIn: (
            "http://objects/" + Params["Key"]
        )
        for module in (storage, jobs):
            item = patch.object(module, "client", return_value=self.store)
            item.start()
            self.addCleanup(item.stop)

    def upload(self, task="count", **extra):
        data = {"task": task, "images": SimpleUploadedFile("masked.name.PNG", b"pixels"), **extra}
        return self.owner.post("/atelier/", data)

    def call(self, action=None, job=None, token="first", host="alpha.localhost", **data):
        url = f"/api/v1/jobs/{job['id']}/" if job else "/api/v1/jobs/claim/"
        return Browser(HTTP_HOST=host).post(
            url,
            content_type="application/json",
            data=json.dumps({"action": action, "lease": job["lease"] if job else "", **data}),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    @override_settings(ORTHANC_TENANTS={"alpha"})
    def test_orthanc_descriptor_is_private_and_bound_to_the_authorized_hospital(self):
        uid = "-".join(["a" * 8] * 5)
        values = {"task": "count", "orthanc_id": uid, "orthanc_resource": "series"}
        self.assertContains(self.owner.get("/atelier/"), "Orthanc")
        self.assertEqual(self.second.post("/atelier/", values).status_code, 400)
        self.assertEqual(
            self.owner.post("/atelier/", {**values, "orthanc_id": "not-an-id"}).status_code, 400
        )
        self.assertEqual(
            self.owner.post("/atelier/", {**values, "task": "segment"}).status_code, 400
        )
        self.assertEqual(self.owner.post("/atelier/", values).status_code, 302)
        job = self.call().json()["job"]
        self.assertEqual((job["tenant_schema"], job["dataset"]), ("alpha", "orthanc"))
        self.assertNotIn(uid, str(job))
        self.assertNotIn(uid, str(ImagingJob.objects.get(pk=job["id"]).inputs))

    def test_three_hospitals_full_count_workflow_and_owner_download(self):
        self.assertContains(self.owner.get("/atelier/"), "Comptage")
        self.assertEqual(self.upload().status_code, 302)
        for host, token in (("beta.localhost", "second"), ("gamma.localhost", "third")):
            with self.subTest(worker=host):
                self.assertEqual(self.call(host=host, token=token).json(), {"job": None})
                self.assertEqual(self.call(token=token).status_code, 403)
        job = self.call().json()["job"]
        self.assertEqual(job["task"], "count")
        self.assertNotIn("masked.name", str(job["inputs"]))
        self.assertEqual(self.call().json(), {"job": None})
        self.assertEqual(self.call("heartbeat", job).status_code, 200)
        for action, args, code in [
            ("done", {}, 409),
            ("progress", {"completed": 2, "total": 1}, 400),
            ("progress", {"completed": 1, "total": 2}, 200),
            ("progress", {"completed": 0, "total": 2}, 400),
            ("progress", {"completed": 2, "total": 3}, 400),
            ("unknown", {}, 400),
            ("progress", {"completed": 2, "total": 2}, 200),
            ("output", {}, 200),
            ("done", {}, 200),
        ]:
            with self.subTest(action=action, args=args):
                self.assertEqual(self.call(action, job, **args).status_code, code)
        progress = self.owner.get("/atelier/progress/").json()["jobs"][0]
        self.assertEqual(
            (progress["state"], progress["completed"], progress["total"]), ("done", 2, 2)
        )
        for browser in (self.second, self.login(self.carol, "gamma.localhost")):
            self.assertEqual(browser.get("/atelier/progress/").json(), {"jobs": []})
            self.assertEqual(browser.get(progress["download"]).status_code, 404)
        self.store.get_object.return_value = {"Body": io.BytesIO(b'{"count":3}')}
        response = self.owner.get(progress["download"])

        async def collect():
            return b"".join([part async for part in response.streaming_content])

        self.assertEqual(async_to_sync(collect)(), b'{"count":3}')
        self.assertTrue(response.headers["Content-Disposition"].endswith('.json"'))

    def test_owner_switches_the_language_of_the_workshop(self):
        labels = {
            "fr": "Comptage d’instances",
            "en": "Instance counting",
            "nl": "Instanties tellen",
            "de": "Instanzzählung",
        }
        for language, label in labels.items():
            response = self.owner.post("/language/", {"language": language, "next": "/atelier/"})
            self.assertEqual(response.status_code, 302)
            page = self.owner.get("/atelier/")
            self.assertContains(page, f'lang="{language}"')
            self.assertContains(page, label)

    def test_expiry_retry_cannot_overwrite_another_attempt_or_site(self):
        self.upload()
        first = self.call().json()["job"]
        ImagingJob.objects.filter(pk=first["id"]).update(
            expires=timezone.now() - timedelta(seconds=1)
        )
        second = self.call().json()["job"]
        self.assertNotEqual(first["lease"], second["lease"])
        self.assertEqual(self.call("failed", first).status_code, 409)
        self.assertEqual(
            self.call("failed", second, token="second", host="beta.localhost").status_code, 409
        )
        self.assertEqual(self.call("failed", second).status_code, 200)
        self.assertEqual(self.owner.get("/atelier/progress/").json()["jobs"][0]["attempt"], 2)

    def test_upload_validation_and_local_federation(self):
        self.assertEqual(self.upload("segment").status_code, 400)
        for extra in (
            {"epochs": "300"},
            {"encoder": "unknown"},
            {"images": SimpleUploadedFile("a.txt", b"x")},
            {"task": "invalid"},
            {"images": SimpleUploadedFile("a.png", b"")},
            {"images": [SimpleUploadedFile("a.png", b"x"), SimpleUploadedFile("a.tif", b"x")]},
        ):
            self.assertEqual(self.upload(**extra).status_code, 400)
        self.assertEqual(self.upload("federated").status_code, 400)
        self.assertEqual(self.owner.post("/atelier/", {"task": "federated"}).status_code, 302)
        job = self.call().json()["job"]
        self.assertEqual((job["inputs"], job["study"]), ([], settings.FEDERATION_STUDY))
        self.assertEqual(
            self.upload(
                "segment", masks=SimpleUploadedFile("masked.name.tif", b"mask")
            ).status_code,
            302,
        )
        self.assertEqual(set(self.call().json()["job"]["inputs"][0]), {"image", "mask"})
        self.store.upload_fileobj.side_effect = ClientError(
            {"Error": {"Code": "503", "Message": "offline"}}, "PutObject"
        )
        self.assertContains(self.upload(), "Stockage", status_code=400)
        self.assertTrue(ImagingJob.objects.filter(state="failed").exists())
        self.store.delete_objects.assert_called_once()

    def test_membership_worker_input_and_scientific_service(self):
        self.alpha.add_user(self.member)
        member = self.login(self.member, "alpha.localhost")
        self.assertEqual(member.get("/atelier/").status_code, 403)
        self.assertEqual(member.get("/atelier/progress/").status_code, 403)
        self.assertEqual(Browser(HTTP_HOST="alpha.localhost").get("/atelier/").status_code, 302)
        self.upload()
        job = self.call().json()["job"]
        for raw in ("{", "[]"):
            response = Browser(HTTP_HOST="alpha.localhost").post(
                f"/api/v1/jobs/{job['id']}/",
                data=raw,
                content_type="application/json",
                HTTP_AUTHORIZATION="Bearer first",
            )
            self.assertEqual(response.status_code, 400)
        self.assertContains(member.get("/modeles/"), "Catalogue")
        with patch("website.imaging_views.httpx.AsyncClient") as client:
            response = MagicMock()
            response.json.return_value = {"guidance": "Test evidence", "matches": []}
            get = AsyncMock(return_value=response)
            client.return_value.__aenter__.return_value.get = get
            self.assertContains(
                member.get("/modeles/?goal=count&public_query=microscopy"), "Test evidence"
            )
            call = get.await_args
            assert call is not None
            self.assertEqual(call.kwargs["params"]["public_query"], "microscopy")
            get.side_effect = httpx.ConnectError("unavailable")
            self.assertContains(member.get("/modeles/?goal=count"), "indisponible")

    def test_storage_and_idempotent_initialization(self):
        for suffix in ("nii.gz", "dcm"):
            file = SimpleUploadedFile(f"sample.{suffix}", b"img")
            self.assertEqual(storage.pair_uploads([file], [], False)[0][0][1], "." + suffix)
        with patch(
            "website.management.commands.initialize_workshop.client", return_value=self.store
        ):
            call_command("initialize_workshop", email="example@example.test")
            error = ClientError(
                {"ResponseMetadata": {"HTTPStatusCode": 404}, "Error": {"Code": "404"}},
                "HeadBucket",
            )
            self.store.head_bucket.side_effect = error
            call_command("initialize_workshop", email="example@example.test")
            self.store.create_bucket.assert_called_once()
            error.response["ResponseMetadata"]["HTTPStatusCode"] = 403
            with self.assertRaises(ClientError):
                call_command("initialize_workshop", email="example@example.test")
        with patch("website.storage.boto3.client") as make:
            # Exercise the actual SigV4/path-style client constructor.
            self.assertIs(make_object_client().raw, make.return_value)
            self.assertEqual(make.call_args.kwargs["config"].s3, {"addressing_style": "path"})
