import io
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from workshop_ml import orthanc


class OrthancTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.uid = "-".join(["a" * 8] * 5)
        self.two = "-".join(["b" * 8] * 5)
        self.series = {"ID": self.uid, "Instances": [self.two, self.uid]}
        self.content = b"synthetic-dicom"
        self.override = {}
        self.requests = []

        def respond(req):
            self.requests.append(req.url.path)
            if req.url.path.startswith("/series/"):
                return httpx.Response(200, json=self.series)
            return httpx.Response(
                200,
                headers={"content-type": "application/dicom", **self.override},
                content=self.content,
            )

        self.client = httpx.Client(base_url="https://pacs/", transport=httpx.MockTransport(respond))
        self.addCleanup(self.client.close)

    def test_scoped_series_import_and_limits(self):
        sizes = []
        with patch.object(orthanc, "connection", return_value=self.client):
            cases = orthanc.retrieve(
                "alpha", {"resource": "series", "id": self.uid}, self.root, on_receive=sizes.append
            )
        self.assertEqual([case["orthanc_instance_id"] for case in cases], [self.two, self.uid])
        self.assertEqual(
            sizes,
            [
                len(httpx.Response(200, json=self.series).content),
                len(self.content),
                len(self.content),
            ],
        )
        self.assertEqual(cases[1]["image"].read_bytes(), self.content)
        self.assertEqual(
            self.requests,
            [
                "/series/" + self.uid,
                "/instances/" + self.two + "/file",
                "/instances/" + self.uid + "/file",
            ],
        )
        for bad in ({"resource": "other", "id": self.uid}, {"resource": "series", "id": "invalid"}):
            with self.assertRaises(ValueError):
                orthanc.retrieve("alpha", bad, self.root)

    def test_single_instance_retains_its_orthanc_id(self):
        with patch.object(orthanc, "connection", return_value=self.client):
            cases = orthanc.retrieve("alpha", {"resource": "instance", "id": self.two}, self.root)
        self.assertEqual([case["orthanc_instance_id"] for case in cases], [self.two])
        self.assertEqual(self.requests, ["/instances/" + self.two + "/file"])

    def test_incomplete_or_unexpected_replies(self):
        for series in (
            {"ID": "different"},
            {"ID": self.uid, "Instances": []},
            {"ID": self.uid, "Instances": [self.uid] * 2},
        ):
            self.series = series
            client = httpx.Client(
                base_url="https://pacs/",
                transport=httpx.MockTransport(lambda req: httpx.Response(200, json=self.series)),
            )
            with (
                patch.object(orthanc, "connection", return_value=client),
                self.assertRaises(ValueError),
            ):
                orthanc.retrieve("alpha", {"resource": "series", "id": self.uid}, self.root)
        for headers, data, limit in (
            ({"content-type": "text/plain"}, b"x", 4),
            ({"content-encoding": "deflate"}, b"", 9),
            ({"content-type": "application/dicom"}, b"", 4),
            ({"content-type": "application/dicom"}, b"large", 2),
        ):
            with (
                httpx.Client(
                    base_url="https://pacs/",
                    transport=httpx.MockTransport(
                        lambda req: httpx.Response(200, headers=headers, content=data)
                    ),
                ) as client,
                self.assertRaises(ValueError),
            ):
                orthanc.read_limited(client, "file", "application/dicom", limit, io.BytesIO())

    def test_credentials_stay_on_the_configured_origin(self):
        password = self.root / "secret"
        password.write_text("test-only")
        env = {
            "ORTHANC_TENANT": "alpha",
            "ORTHANC_URL": "https://pacs.test/orthanc",
            "ORTHANC_USER": "reader",
            "ORTHANC_PASSWORD_FILE": str(password),
        }
        with patch.dict(os.environ, env):
            with orthanc.connection("alpha") as client:
                self.assertEqual(client.base_url.host, "pacs.test")
                self.assertFalse(client.follow_redirects)
            with self.assertRaises(ValueError):
                orthanc.connection("beta")
            for endpoint in (
                "http://pacs.test",
                "https://user@pacs.test",
                "https://pacs.test/?a",
                "https://pacs.test/#private",
            ):
                with (
                    patch.dict(os.environ, {"ORTHANC_URL": endpoint}),
                    self.assertRaises(ValueError),
                ):
                    orthanc.connection("alpha")
            with (
                patch.dict(os.environ, {"ORTHANC_URL": "http://127.0.0.1:8042"}),
                orthanc.connection("alpha"),
            ):
                pass
            password.write_text("")
            with self.assertRaises(ValueError):
                orthanc.connection("alpha")

    def test_one_shot_pipe_supplies_only_the_authorized_connection(self):
        password = secrets.token_urlsafe(24)
        env = {
            "ORTHANC_TENANT": "alpha",
            "ORTHANC_URL": "http://127.0.0.1:8042",
            "ORTHANC_USER": "reader",
            "ORTHANC_PASSWORD_FILE": "-",
        }
        with (
            io.TextIOWrapper(io.BytesIO((password + "\r\n").encode())) as pipe,
            patch("sys.stdin", pipe),
            patch.dict(os.environ, env),
            patch.object(Path, "read_text", side_effect=AssertionError("unexpected file access")),
            patch.object(httpx, "Client", wraps=httpx.Client) as client,
        ):
            with self.assertRaisesRegex(ValueError, "unavailable for this tenant"):
                orthanc.connection("beta")
            with orthanc.connection("alpha"):
                user, received = client.call_args.kwargs["auth"]
                self.assertEqual(user, "reader")
                self.assertTrue(secrets.compare_digest(received, password))
            with self.assertRaisesRegex(ValueError, "Missing Orthanc service identity"):
                orthanc.connection("alpha")
