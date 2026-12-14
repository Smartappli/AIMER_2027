import hashlib
import json
import os
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import certifi

from tools import hospital_build as build


class BuildTrustTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.ca = self.root / "public CA.pem"
        self.pem = build.CERTIFICATE.findall(Path(certifi.where()).read_bytes())[0] + b"\n"
        self.ca.write_bytes(self.pem)

    def test_build_only_override_and_cleanup(self):
        with patch.dict(os.environ, {build.CA_FILE: str(self.ca)}):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                with build.build_options(("worker", "knowledge")) as options:
                    self.assertEqual(options[0], "-f")
                    override = Path(options[1])
                    model = json.loads(override.read_bytes())
                    self.assertEqual(set(model["services"]), {"worker", "knowledge"})
                    source = Path(model["secrets"][build.SECRET]["file"].replace("$$", "$"))
                    self.assertNotEqual(source, self.ca)
                    self.assertEqual(source.read_bytes(), build.public_roots(self.ca))
                    digest = hashlib.sha256(source.read_bytes()).hexdigest()
                    for service in model["services"].values():
                        self.assertEqual(service["build"]["secrets"], [build.SECRET])
                        self.assertEqual(
                            service["build"]["args"], {"AIMER_BUILD_CA_SHA256": digest}
                        )
                    raise RuntimeError("interrupted")
        self.assertFalse(source.exists())
        self.assertFalse(override.exists())
        self.assertEqual(self.ca.read_bytes(), self.pem)

    def test_pem_line_endings_and_unterminated_block(self):
        self.ca.write_bytes(self.pem.replace(b"\n", b"\r\n") + b"\n" + self.pem)
        self.assertEqual(build.public_roots(self.ca), self.pem * 2)
        self.ca.write_bytes(b"-----BEGIN CERTIFICATE-----" + b"\n" * 8192)
        with self.assertRaisesRegex(ValueError, build.CA_FILE):
            build.public_roots(self.ca)

    def test_default_and_rejected_inputs(self):
        with patch.dict(os.environ, {}, clear=True), build.build_options(("worker",)) as options:
            self.assertEqual(options, [])
        for path in (Path("relative.pem"), self.root, self.root / "missing"):
            with self.assertRaisesRegex(ValueError, build.CA_FILE):
                build.public_roots(path)
        for payload in (b"", b"malformed", self.pem + b"private data", b"---\n" + self.pem):
            self.ca.write_bytes(payload)
            with self.assertRaisesRegex(ValueError, build.CA_FILE):
                build.public_roots(self.ca)
