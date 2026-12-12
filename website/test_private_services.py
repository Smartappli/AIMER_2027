import io
import json
import socket
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from imaging.workshop_ml import private_pdf

from . import workspace_search
from .workspace_ollama import local_endpoint


class PrivateServiceTests(SimpleTestCase):
    def test_pdf_frames_validate_length_before_reading_the_body(self):
        body = b"example"
        self.assertEqual(private_pdf.read_frame(io.BytesIO(len(body).to_bytes(4) + body), 7), body)
        for data, error in (
            (b"\x00", OSError),
            (bytes(4), ValueError),
            ((8).to_bytes(4) + body, ValueError),
            ((7).to_bytes(4) + b"ab", OSError),
        ):
            with self.subTest(data=data), self.assertRaises(error):
                private_pdf.read_frame(io.BytesIO(data), 7)

    def test_native_pdf_process_receives_only_the_platform_environment(self):
        with (
            patch.dict("os.environ", {"PGPASSWORD": "test", "MEDICAL_KEYRING": "/example"}),
            patch.object(private_pdf.subprocess, "run") as child,
            patch.object(private_pdf, "MAX_REPLY", 12),
        ):
            child.return_value.stdout = b"{}"
            self.assertEqual(private_pdf.extract(b"%PDF-1.7"), b"{}")
            options = child.call_args.kwargs
            self.assertNotIn("PGPASSWORD", options["env"])
            self.assertNotIn("MEDICAL_KEYRING", options["env"])
            self.assertIn("-I", child.call_args.args[0])
            with self.assertRaises(ValueError):
                private_pdf.extract(b"invalid")
            child.return_value.stdout = bytes(13)
            with self.assertRaises(ValueError):
                private_pdf.extract(b"%PDF-1.7")

    @override_settings(WORKSPACE_PDF_SOCKET="isolated-parser")
    def test_portal_accepts_only_bounded_page_references_from_the_parser(self):
        invalid_rows: tuple[object, ...] = (
            {},
            [{}],
            [[False, 0, "x"]],
            [[401, 0, "x"]],
            [[1, -1, "x"]],
            [[1, 0, "x" * 1201]],
            [],
        )
        for rows in invalid_rows:
            with (
                self.subTest(rows=rows),
                patch.object(private_pdf, "request", return_value=json.dumps({"passages": rows})),
                self.assertRaises(workspace_search.InvalidPDF),
            ):
                workspace_search.pdf_passages(b"%PDF-1.7")

    def test_ollama_requires_a_resolved_origin_inside_the_site_networks(self):
        with (
            override_settings(WORKSPACE_OLLAMA_NETWORKS="0.0.0.0/0"),
            patch.object(socket, "getaddrinfo") as resolver,
        ):
            with self.assertRaises(ValueError):
                local_endpoint("http://models.example")
            resolver.assert_not_called()
        with override_settings(WORKSPACE_OLLAMA_NETWORKS="fd00:1::/64"):
            dns_answers: tuple[list, OSError] = ([], OSError("DNS unavailable"))
            for answer in dns_answers:
                options = (
                    {"side_effect": answer}
                    if isinstance(answer, OSError)
                    else {"return_value": answer}
                )
                with patch.object(socket, "getaddrinfo", **options), self.assertRaises(ValueError):
                    local_endpoint("https://models.example")
            with patch.object(
                socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("fd00:1::7", 443))]
            ):
                url, host, name = local_endpoint("https://models.example")
            self.assertEqual(
                (url.host, host, name), ("fd00:1::7", "models.example", "models.example")
            )
