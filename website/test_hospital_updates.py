import io
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import tempfile
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from tools import hospital_handover as progress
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

    def sync_site(self):
        self.state.mkdir()
        config = dict(mode="standalone", site="north", project="aimer-north-1234abcd")
        (self.state / "hospital.json").write_text(json.dumps(config))
        return self.home / "cache"

    def test_scheduled_check_only_reports_newer_native_builds(self):
        cache = self.sync_site()
        command = ["--directory", str(self.state), "update", "sync"]
        with (
            patch.object(installer, "FROZEN", True),
            patch.object(installer, "INSTALLER_ROOT", self.software),
            patch.object(updates, "gh", side_effect=self.fake_gh) as gh,
        ):
            installer.main(command)
            self.assertEqual(json.loads(self.output.getvalue())["status"], "available")
            self.assertEqual(gh.call_count, 2)
            self.entry["headSha"] = "a" * 40
            result = updates.sync(self.state, self.software, installer, cache)
            self.assertEqual(result["status"], "current")
            self.assertEqual(gh.call_count, 3)
            self.assertFalse(cache.exists())
        self.assertEqual([x.name for x in self.state.iterdir()], ["hospital.json"])

    def test_scheduled_download_reuses_only_a_reverified_archive(self):
        cache = self.sync_site()
        with (
            patch.object(updates, "gh", side_effect=self.fake_gh) as gh,
            patch.object(updates, "candidate") as launch,
            patch.object(installer, "operate") as operate,
        ):
            first = updates.sync(self.state, self.software, installer, cache)
            self.assertEqual(first["status"], "staged")
            staged = cache / first["archive"]
            self.assertEqual(staged.read_bytes(), b"synthetic")
            self.assertEqual(list(staged.parent.iterdir()), [staged])
            second = updates.sync(self.state, self.software, installer, cache)
            self.assertEqual(second, first | {"status": "cached"})
            calls = [call.args[:2] for call in gh.call_args_list]
            self.assertEqual(calls.count(("run", "download")), 1)
            self.assertEqual(calls.count(("attestation", "verify")), 2)
            self.assertNotIn(str(self.home), json.dumps(second))
            staged.write_bytes(b"damaged")
            with (
                patch.object(updates, "verify", side_effect=ValueError("bad proof")),
                self.assertRaisesRegex(ValueError, "bad proof"),
            ):
                updates.sync(self.state, self.software, installer, cache)
            self.assertEqual(staged.read_bytes(), b"damaged")
            launch.assert_not_called()
            operate.assert_not_called()

    def test_sync_refuses_offline_or_unsafe_scheduling_before_network_access(self):
        cache = self.sync_site()
        args = Namespace(operation="sync", cache=cache)
        with patch.object(updates, "gh") as gh:
            with self.assertRaisesRegex(ValueError, "native"):
                updates.operate(args, self.state, self.software, False, installer)
            for name in (installer.offline.MANIFEST, installer.offline.OVERRIDE):
                (self.state / name).touch()
                with self.assertRaisesRegex(ValueError, "offline"):
                    updates.sync(self.state, self.software, installer, cache)
                (self.state / name).unlink()
            for path in (Path("relative"), self.state / "cache", self.software, self.home):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    updates.sync(self.state, self.software, installer, path)
            gh.assert_not_called()

    def test_failed_or_concurrent_sync_does_not_publish_a_delivery(self):
        cache = self.sync_site()
        cache.mkdir()
        with patch.object(updates, "gh", side_effect=self.fake_gh):
            with (
                installer.exclusive_change(cache, ".sync.lock"),
                self.assertRaisesRegex(ValueError, "already"),
            ):
                updates.sync(self.state, self.software, installer, cache)
            with (
                patch.object(updates, "verify", side_effect=ValueError("expired")),
                self.assertRaisesRegex(ValueError, "expired"),
            ):
                updates.sync(self.state, self.software, installer, cache)
            self.assertEqual([x.name for x in cache.iterdir()], [".sync.lock"])
        with (
            patch.object(updates, "latest", return_value=(42, self.commit)),
            patch.object(updates, "gh", return_value="diverged"),
            self.assertRaisesRegex(ValueError, "descendant"),
        ):
            updates.sync(self.state, self.software, installer, cache)

    def test_windows_sync_checks_the_installed_publisher_before_publication(self):
        cache = self.sync_site()
        self.archive = "aimer-win32-amd64-123456789abc.zip"
        with (
            patch.object(
                updates, "target", return_value=("windows-2025", "aimer-win32-amd64-*.zip")
            ),
            patch.object(updates, "gh", side_effect=self.fake_gh),
            patch.object(updates.authenticode, "verify_archive", return_value="New publisher"),
            patch.object(updates.authenticode, "publisher", return_value="Current publisher"),
            self.assertRaisesRegex(ValueError, "publisher differs"),
        ):
            updates.sync(self.state, self.software, installer, cache)
        self.assertFalse(any(cache.glob("*/*.zip")))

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

    def test_extract_only_after_verification_and_check_embedded_revision(self):
        src = self.home / "build" / "aimer"
        src.mkdir(parents=True)
        version = {"commit": self.commit, "platform": sys.platform, "machine": platform.machine()}
        (src / "version.json").write_text(json.dumps(version))
        (src / ("aimer.exe" if os.name == "nt" else "aimer")).write_bytes(b"synthetic")
        fmt = "zip" if os.name == "nt" else "gztar"
        archive = Path(
            shutil.make_archive(
                str(self.home / "example"), fmt, root_dir=src.parent, base_dir="aimer"
            )
        )
        with patch.object(updates, "verify", side_effect=ValueError("invalid signature")):
            with self.assertRaisesRegex(ValueError, "invalid signature"):
                updates.unpack(archive, self.commit, self.home / "bad")
        self.assertFalse((self.home / "bad" / "aimer").exists())
        with (
            patch.object(updates, "verify", return_value="Publisher") as verify,
            patch.object(updates.authenticode, "publisher", return_value="Publisher"),
        ):
            exe = updates.unpack(archive, self.commit, self.args.destination)
            self.assertEqual(exe.read_bytes(), b"synthetic")
            self.assertEqual(verify.call_args.args[0], self.args.destination / archive.name)
            with self.assertRaisesRegex(ValueError, "approved commit"):
                updates.unpack(archive, "c" * 40, self.home / "other")

    def journal(self):
        self.sync_site()
        clone = self.args.destination / "site"
        clone.mkdir(parents=True)
        config = dict(mode="standalone", project="aimer-north-1234abce")
        (clone / "hospital.json").write_text(json.dumps(config))
        return progress.Journal(self.state, self.args.destination, self.commit)

    def test_handover_checks_the_clone_before_returning(self):
        source = Mock()
        journal = self.journal()
        with patch.object(updates, "candidate") as run:
            updates.handover("aimer", self.state, self.args.destination, True, source, journal)
        source.recovery.backup.assert_called_once_with(
            self.state, self.args.destination / "backup", source.vault
        )
        source.recovery.restore.assert_called_once_with(
            self.args.destination / "site", self.args.destination / "backup", source.vault
        )
        self.assertEqual(
            [item.args[2:] for item in run.call_args_list],
            [("validate",), ("up",), ("check", "--medical")],
        )
        source.run_operation.assert_not_called()
        with (
            patch.object(updates, "gh") as network,
            patch.object(installer.recovery, "docker", side_effect=["", "running"]),
            patch.object(installer.recovery, "source_volumes") as stopped,
            redirect_stdout(io.StringIO()) as out,
        ):
            installer.main(
                ["--directory", str(self.state), "update", "status", str(self.args.destination)]
            )
        report = json.loads(out.getvalue())
        self.assertTrue(report["consistent"])
        self.assertEqual(report["phase"], "candidate_checked")
        self.assertEqual(report["original"], "inactive")
        self.assertEqual(report["candidate"], "active")
        self.assertNotIn("north", out.getvalue())
        self.assertNotIn(str(self.home), out.getvalue())
        stopped.assert_called_once()
        network.assert_not_called()

    def test_interruption_and_unconfirmed_activity_require_operator_review(self):
        journal = self.journal()
        with (
            patch.object(updates, "candidate", side_effect=[None, KeyboardInterrupt()]),
            self.assertRaises(KeyboardInterrupt),
        ):
            updates.handover("aimer", self.state, self.args.destination, False, Mock(), journal)
        with (
            patch.object(installer.recovery, "docker", return_value="running"),
            patch.object(updates, "candidate") as start,
            redirect_stdout(io.StringIO()) as out,
            self.assertRaises(SystemExit) as exit_code,
        ):
            installer.main(
                ["--directory", str(self.state), "update", "status", str(self.args.destination)]
            )
        self.assertEqual(exit_code.exception.code, 2)
        report = json.loads(out.getvalue())
        self.assertFalse(report["consistent"])
        self.assertEqual(report["phase"], "start_candidate")
        start.assert_not_called()
        journal.record("candidate_checked")
        recovery = Mock()
        recovery.docker.side_effect = OSError("private")
        report = progress.inspect(self.state, self.args.destination, recovery)
        self.assertEqual(report["candidate"], "unknown")
        self.assertFalse(report["consistent"])
        recovery.docker.side_effect = None
        recovery.docker.return_value = "running"
        self.assertFalse(
            progress.inspect(self.state, self.args.destination, recovery)["consistent"]
        )

    def test_corrupt_or_unrelated_checkpoints_fail_closed(self):
        journal = self.journal()
        flushed = []
        fsync = os.fsync

        def capture(fd):
            flushed.append("directory" if stat.S_ISDIR(os.fstat(fd).st_mode) else "file")
            return fsync(fd)

        with patch.object(progress.os, "fsync", side_effect=capture):
            journal.record("backup")
        expected = ["file"]
        if os.name == "posix" and hasattr(os, "O_DIRECTORY"):
            expected.append("directory")
        self.assertEqual(flushed, expected)
        path = self.args.destination / progress.FILENAME
        previous = path.read_bytes()
        with patch.object(progress.os, "replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                journal.record("restore")
            with redirect_stderr(io.StringIO()) as error:
                journal.rollback("stop_candidate")
            self.assertIn("Inspect both", error.getvalue())
        self.assertEqual(path.read_bytes(), previous)
        self.assertNotIn(b"north", previous)
        recovery = Mock()
        with self.assertRaises(ValueError):
            progress.inspect(self.args.destination / "site", self.args.destination, recovery)
        path.write_text("{}")
        with self.assertRaises(ValueError):
            progress.inspect(self.state, self.args.destination, recovery)
        recovery.docker.assert_not_called()

    def test_restarts_original_only_after_stopping_failed_candidate(self):
        source = Mock()
        journal = self.journal()
        failure = subprocess.CalledProcessError(1, ["check"])
        for stop_failure in (False, True):
            with self.subTest(stop_failure=stop_failure):
                source.reset_mock()
                source.recovery.source_volumes.side_effect = (
                    ValueError("running") if stop_failure else None
                )
                with patch.object(
                    updates, "candidate", side_effect=[None, None, failure, None]
                ) as run:
                    with self.assertRaisesRegex(
                        ValueError, "left offline" if stop_failure else "restarted"
                    ):
                        updates.handover(
                            "aimer", self.state, self.args.destination, False, source, journal
                        )
                expected = "stop_candidate" if stop_failure else "original_checked"
                entry = json.loads((self.args.destination / progress.FILENAME).read_bytes())
                self.assertEqual(entry["phase"], expected)
                self.assertEqual(run.call_args.args[2:], ("stop",))
                if stop_failure:
                    source.run_operation.assert_not_called()
                else:
                    self.assertEqual(
                        source.run_operation.call_args.args[:3], (self.state, "up", False)
                    )

    def test_apply_requires_installed_package_and_stopped_original(self):
        self.args.operation = "apply"
        self.args.medical = False
        self.args.archive = self.home / self.archive
        self.state.mkdir()
        (self.state / "hospital.json").write_text("{}")
        with patch.object(updates, "gh", side_effect=self.fake_gh):
            with self.assertRaisesRegex(ValueError, "native package"):
                updates.operate(self.args, self.state, self.software, False)
            source = Mock()
            source.offline.MANIFEST = installer.offline.MANIFEST
            source.exclusive_change.return_value = redirect_stdout(io.StringIO())
            source.recovery.source_volumes.side_effect = ValueError("still running")
            with self.assertRaisesRegex(ValueError, "still running"):
                updates.operate(self.args, self.state, self.software, True, source)
        source.recovery.backup.assert_not_called()
        self.assertFalse(self.args.destination.exists())
