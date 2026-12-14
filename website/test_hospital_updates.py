import io
import json
import subprocess
import tempfile
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tools import hospital_updates as updates
from tools import install_hospital as installer


class UpdateTests(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state, self.software = self.home / "site", self.home / "software"
        self.software.mkdir()
        (self.software / "version.json").write_text(
            json.dumps({"commit": "a" * 40}), encoding="utf-8"
        )
        self.commit = "b" * 40
        self.args = Namespace(
            operation="fetch", commit=self.commit, destination=self.home / "package"
        )
        self.archive = "aimer-linux-x86_64-123456789abc.tar.gz"
        self.enterContext(
            patch.object(
                updates, "target", return_value=("ubuntu-24.04", "aimer-linux-x86_64-*.tar.gz")
            )
        )
        self.entry = dict(
            displayTitle="Hospital packages Windows and Linux",
            event="workflow_dispatch",
            headBranch="main",
            conclusion="success",
            headSha=self.commit,
            databaseId=42,
        )
        self.output = self.enterContext(redirect_stdout(io.StringIO()))

    def fake_gh(self, *args):
        if args[:2] == ("run", "list"):
            return json.dumps([self.entry])
        if args[:2] == ("run", "download"):
            folder = Path(args[-1])
            (folder / self.archive).write_bytes(b"synthetic")
            (folder / "other").write_bytes(b"ignored")
        if args[0] == "api":
            return "ahead"
        return ""

    def test_check_filters_pr_or_failed_builds_without_mutating_the_site(self):
        for changes in (
            {"event": "pull_request"},
            {"headBranch": "other"},
            {"conclusion": "failure"},
            {"headSha": "invalid"},
            {"displayTitle": "Hospital packages macOS"},
        ):
            with patch.object(updates, "gh", return_value=json.dumps([self.entry | changes])):
                with self.assertRaisesRegex(ValueError, "No approved build"):
                    updates.latest()
        with patch.object(updates, "gh", side_effect=self.fake_gh):
            installer.main(["--directory", str(self.state), "update", "check"])
        self.assertEqual(json.loads(self.output.getvalue())["approved_commit"], self.commit)
        self.assertFalse(self.state.exists())

    def test_stages_only_the_verified_file(self):
        with patch.object(updates, "gh", side_effect=self.fake_gh) as gh:
            updates.operate(self.args, self.state, self.software, True)
        self.assertEqual(
            list(self.args.destination.iterdir()), [self.args.destination / self.archive]
        )
        self.assertFalse(self.state.exists())
        cmd = gh.call_args.args
        self.assertEqual(cmd[:2], ("attestation", "verify"))
        self.assertIn(self.commit, cmd)
        self.assertIn("refs/heads/main", cmd)
        self.assertIn("--deny-self-hosted-runners", cmd)
        self.assertIn("Smartappli/AIMER_2027/.github/workflows/installer-packages.yml", cmd)

    def test_rejects_replaced_or_older_revision_and_failed_proof(self):
        with patch.object(updates, "latest", return_value=(42, self.commit)):
            self.args.commit = "c" * 40
            with self.assertRaisesRegex(ValueError, "changed"):
                updates.operate(self.args, self.state, self.software, True)
            self.args.commit = self.commit
            with (
                patch.object(updates, "gh", return_value="behind"),
                self.assertRaisesRegex(ValueError, "descendant"),
            ):
                updates.operate(self.args, self.state, self.software, True)
            with (
                patch.object(updates, "gh", side_effect=self.fake_gh),
                patch.object(updates, "verify", side_effect=ValueError("unsigned")),
                self.assertRaisesRegex(ValueError, "unsigned"),
            ):
                updates.operate(self.args, self.state, self.software, True)
            self.assertFalse(self.args.destination.exists())
            self.args.destination = self.state / "wrong"
            with self.assertRaisesRegex(ValueError, "outside"):
                updates.operate(self.args, self.state, self.software, False)

    def test_offline_verification_requires_a_bundle_and_separate_trust_root(self):
        package = self.home / self.archive
        package.write_bytes(b"synthetic")
        with self.assertRaisesRegex(ValueError, "both"):
            updates.verify(package, self.commit, bundle=self.home / "proof")
        with patch.object(updates, "gh") as gh:
            installer.main(
                [
                    "--directory",
                    str(self.state),
                    "update",
                    "verify",
                    self.commit,
                    str(package),
                    "--bundle",
                    str(self.home / "proof"),
                    "--trusted-root",
                    str(self.home / "roots"),
                ]
            )
            self.assertIn("--custom-trusted-root", gh.call_args.args)

    def test_gh_errors_do_not_echo_environment_or_logs(self):
        with patch.object(
            subprocess,
            "run",
            side_effect=subprocess.CalledProcessError(1, ["gh"], stderr=b"private"),
        ):
            with self.assertRaisesRegex(ValueError, "GitHub CLI") as caught:
                updates.gh("version")
            self.assertNotIn("private", str(caught.exception))
