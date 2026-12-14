import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

from tools import finalize_hospital_package as release
from tools import hospital_authenticode as signatures
from tools import hospital_updates as updates


class AuthenticodeTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.source = self.root / "unsigned"
        self.source.mkdir()
        self.output = self.root / "published"
        self.exe = self.root / "name with spaces & punctuation.exe"
        self.exe.write_bytes(b"signed test fixture")
        self.commit = "a" * 40
        self.archive = self.source / "aimer-win32-amd64-0123456789ab.zip"
        with zipfile.ZipFile(self.archive, "w") as archive:
            archive.writestr("aimer/aimer.exe", b"unsigned")
            archive.writestr(
                "aimer/version.json",
                json.dumps({"commit": self.commit, "platform": "win32", "machine": "AMD64"}),
            )

    @skipUnless(sys.platform == "win32", "Windows trust policy")
    def test_windows_rejects_an_unsigned_file(self):
        with self.assertRaisesRegex(ValueError, "trusted"):
            signatures.publisher(self.exe)

    @skipUnless(sys.platform == "win32" and shutil.which("pwsh.exe"), "PowerShell 7 on Windows")
    def test_windows_verifies_a_real_timestamped_microsoft_launcher(self):
        executable = Path(shutil.which("pwsh.exe") or "")
        with patch.dict(os.environ, {"PSMODULEPATH": str(executable.parent / "Modules")}):
            self.assertIn("Microsoft Corporation", signatures.publisher(executable))

    def test_missing_signature_or_blank_subject_is_fatal(self):
        with (
            patch.dict(os.environ, {"SystemRoot": str(self.root)}),
            patch.object(subprocess, "run") as process,
        ):
            process.side_effect = subprocess.CalledProcessError(1, ["powershell"])
            with self.assertRaisesRegex(ValueError, "PowerShell"):
                signatures.publisher(self.exe)
            process.side_effect = subprocess.CalledProcessError(20, ["powershell"])
            with self.assertRaisesRegex(ValueError, "trusted"):
                signatures.publisher(self.exe)
            process.side_effect = None
            process.return_value.stdout = b""
            with self.assertRaisesRegex(ValueError, "publisher"):
                signatures.publisher(self.exe)
            process.return_value.stdout = b"CN=Expected"
            self.assertEqual(signatures.publisher(self.exe), "CN=Expected")
            self.assertNotIn(str(self.exe), process.call_args.args[0][-1])
            self.assertEqual(
                process.call_args.kwargs["env"]["AIMER_IMAGE_TO_VERIFY"], str(self.exe)
            )

    def test_provenance_precedes_inspection_and_duplicate_launchers_are_rejected(self):
        with (
            patch.object(updates, "target", return_value=("windows-2025", "aimer-win32-*.zip")),
            patch.object(updates, "gh", side_effect=ValueError("provenance")),
            patch.object(signatures, "publisher") as check,
        ):
            with self.assertRaisesRegex(ValueError, "provenance"):
                updates.verify(self.archive, self.commit)
            check.assert_not_called()
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr("AIMER/AIMER.EXE", b"different")
        with self.assertRaisesRegex(ValueError, "one Windows"):
            signatures.verify_archive(self.archive)

    def test_only_the_expected_publisher_and_build_can_be_released(self):
        with patch.object(signatures, "publisher", return_value="CN=Expected"):
            for commit, subject in ((self.commit, "CN=Other"), ("b" * 40, "CN=Expected")):
                with self.assertRaises(ValueError):
                    release.finalize(self.source, self.exe, self.output, commit, subject)
        self.assertFalse(self.output.exists())

    def test_final_archive_contains_the_verified_launcher_and_new_digest(self):
        def verify(exe):
            self.assertEqual(exe.read_bytes(), self.exe.read_bytes())
            return "CN=Expected"

        with (
            patch.object(signatures, "publisher", side_effect=verify) as check,
            patch.object(release.packages, "smoke") as smoke,
        ):
            release.finalize(self.source, self.exe, self.output, self.commit, "CN=Expected")
        self.assertEqual(check.call_count, 2)
        smoke.assert_called_once()
        package = self.output / self.archive.name
        with zipfile.ZipFile(package) as archive:
            self.assertEqual(archive.read("aimer/aimer.exe"), self.exe.read_bytes())
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        self.assertEqual(
            (self.output / (package.name + ".sha256")).read_text(), f"{digest}  {package.name}\n"
        )

    @skipUnless(sys.platform == "win32", "Windows publisher continuity")
    def test_rejects_a_publisher_change_before_start(self):
        with (
            patch.object(updates, "verify", return_value="CN=New"),
            patch.object(signatures, "publisher", side_effect=["CN=New", "CN=Installed"]),
            patch.object(updates.platform, "machine", return_value="AMD64"),
            self.assertRaisesRegex(ValueError, "publisher differs"),
        ):
            updates.unpack(self.archive, self.commit, self.root / "candidate")
