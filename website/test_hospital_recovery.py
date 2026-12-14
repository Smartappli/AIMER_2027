import io
import json
import secrets
import subprocess
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tools import hospital_recovery as recovery
from tools import install_hospital as installer


class RecoveryTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state, self.repo = self.root / "source", self.root / "backup"
        self.key = self.root / "operator.key"
        self.enterContext(patch.object(installer.vault, "key_path", return_value=self.key))
        self.enterContext(redirect_stdout(io.StringIO()))
        installer.main(
            [
                "--directory",
                str(self.state),
                "standalone",
                "--site",
                "north",
                "--domain",
                "localhost",
                "--name",
                "Synthetic",
                "--owner-email",
                "owner@example.org",
                "--admin-email",
                "admin@example.org",
                "--configure-only",
            ]
        )
        self.config = json.loads((self.state / "hospital.json").read_text(encoding="utf-8"))
        self.project = self.config["project"]
        self.clone = self.root / "clone"
        self.snapshot = "b" * 64
        self.labels = recovery.REQUIRED | recovery.OPTIONAL
        self.entries = [
            {
                "tags": [recovery.TAG],
                "id": self.snapshot,
                "paths": ["/state", *(f"/volumes/{label}" for label in self.labels)],
            }
        ]

    def test_isolation_and_layout(self):
        for state, repo in (
            (self.state, self.state / "dest"),
            (self.repo / "dest", self.repo),
            (installer.ROOT, self.repo),
            (self.state, self.root / "comma,path"),
        ):
            with self.assertRaises(ValueError):
                recovery.separate_paths(state, repo, installer.ROOT)
        for labels in (self.labels - {"postgres-data"}, self.labels | {"unknown"}):
            with self.assertRaises(ValueError):
                recovery.validate_layout(self.config, labels)
        recovery.validate_layout({"mode": "node"}, set())
        with self.assertRaisesRegex(ValueError, "external"):
            recovery.validate_state(
                self.state, self.repo, dict(self.config, data=str(self.repo)), installer.vault
            )
        (self.state / "compose.local.yaml").touch()
        with self.assertRaisesRegex(ValueError, "Custom"):
            recovery.backup(self.state, self.repo, installer.vault)

    def test_local_mounts_survive_empty_directory_cleanup_and_never_replace_keys(self):
        for folder in ("keys", "data", "trust"):
            marker = self.state / folder / recovery.MOUNT_MARKER
            self.assertTrue(marker.is_file())
            marker.unlink()
        registry = self.state / "keys" / "registry.json"
        registry.write_bytes(b"fixture")
        recovery.check_mounts(self.state, self.config, preserve=True)
        self.assertEqual(registry.read_bytes(), b"fixture")
        self.assertTrue((registry.parent / recovery.MOUNT_MARKER).is_file())
        external = self.root / "external"
        external.mkdir()
        recovery.check_mounts(self.state, dict(self.config, data=str(external)), preserve=True)
        self.assertFalse(list(external.iterdir()))

    def test_missing_keys_blocks_start_and_backup_but_allows_stop_and_status(self):
        keys = self.state / "keys"
        keys.rename(self.root / "saved")
        with patch("subprocess.run") as run:
            for action in ("up", "check", "validate"):
                with self.assertRaisesRegex(ValueError, "keys"):
                    installer.operate(self.state, action)
            with self.assertRaisesRegex(ValueError, "keys"):
                recovery.backup(self.state, self.repo, installer.vault)
            run.assert_not_called()
            installer.operate(self.state, "status")
            installer.operate(self.state, "stop")
            self.assertEqual(run.call_args.args[0][-1], "stop")
        self.assertFalse(keys.exists())
        self.assertFalse(self.repo.exists())

    def test_restore_refuses_a_snapshot_without_the_key_directory(self):
        self.repo.mkdir()
        (self.repo / "complete").write_text(self.snapshot, encoding="ascii")

        def partial_restore(*args, mounts, **kwargs):
            target = next(item for item in mounts if "dst=/out/state" in item)
            path = Path(target.split("src=")[1].split(",dst=")[0])
            for name in ("hospital.json", "credentials.enc"):
                (path / name).write_bytes((self.state / name).read_bytes())
            for name in ("trust", "data"):
                (path / name).mkdir()

        with (
            patch.object(
                recovery, "snapshot", return_value=(self.snapshot, self.config, self.labels)
            ),
            patch.object(recovery, "docker", return_value="") as docker,
            patch.object(recovery, "restic", side_effect=partial_restore),
            self.assertRaisesRegex(ValueError, "keys"),
        ):
            recovery.restore(self.clone, self.repo, installer.vault)
        self.assertFalse(self.clone.exists())
        self.assertEqual(docker.call_args.args[:2], ("volume", "rm"))

    def test_cold_backup_rejects_live_project_or_external_volume_user(self):
        with patch.object(recovery, "docker", side_effect=["running", "", "external"]):
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, "Stop|still uses"):
                    recovery.stopped(self.project, ["volume"])
        with patch.object(recovery, "docker", return_value=""):
            with self.assertRaisesRegex(ValueError, "Missing"):
                recovery.source_volumes(self.config)

    def test_restic_stdin_and_no_secret_in_error(self):
        key = secrets.token_bytes(32)
        with patch.object(recovery.subprocess, "run") as process:
            process.return_value = subprocess.CompletedProcess([], 1, stderr=b"private")
            with self.assertRaisesRegex(ValueError, "operator key") as failure:
                recovery.restic(self.repo, key, "check", "--read-data")
            cmd = process.call_args.args[0]
            self.assertNotIn("private", str(failure.exception))
            self.assertNotIn(key.hex(), str(cmd))
            self.assertIn("/dev/stdin", cmd)
            self.assertIn("--no-lock", cmd)
            self.assertIn("none", cmd)
            self.assertNotIn(process.call_args.kwargs["input"].decode().strip(), str(cmd))

    def test_invalid_snapshots_are_never_extracted(self):
        for bad in (
            [],
            self.entries * 2,
            [dict(self.entries[0], paths=["/state", "/other"])],
            [dict(self.entries[0], id="latest")],
            [dict(self.entries[0], tags=[])],
        ):
            with patch.object(recovery, "restic", side_effect=["", json.dumps(bad)]):
                with self.assertRaises(ValueError):
                    recovery.snapshot(self.repo, b"")
        with self.assertRaisesRegex(ValueError, "new installation"):
            recovery.restore(self.state, self.repo, installer.vault)
        with self.assertRaisesRegex(ValueError, "completion marker"):
            recovery.restore(self.clone, self.repo, installer.vault)

    def test_incomplete_or_corrupt_backup_has_no_completion_marker(self):
        with (
            patch.object(
                recovery,
                "source_volumes",
                return_value={v: f"{self.project}_{v}" for v in self.labels},
            ),
            patch.object(recovery, "docker", return_value=""),
            patch.object(
                recovery, "restic", side_effect=["", "", ValueError("unreadable pack")]
            ) as restic,
        ):
            with self.assertRaisesRegex(ValueError, "unreadable pack"):
                recovery.backup(self.state, self.repo, installer.vault)
            mounts = restic.call_args_list[1].kwargs["mounts"]
            self.assertTrue(all("readonly" in item for item in mounts if item != "--mount"))
        self.assertFalse((self.repo / "complete").exists())

    def test_cold_backup_and_restore_do_not_change_source(self):
        original = (self.state / "credentials.enc").read_bytes()
        files = [
            {
                "Labels": {recovery.VOLUME: label},
                "Name": f"{self.project}_{label}",
                "Driver": "local",
            }
            for label in self.labels | {"pdf-socket"}
        ]

        def docker(*args, **kwargs):
            if args[:2] == ("volume", "ls") and args[-1].startswith("label="):
                return "\n".join(str(item["Name"]) for item in files)
            if args[:2] == ("volume", "inspect"):
                return json.dumps(files)
            return ""

        def restic(_repo, key, command, *args, mounts=(), writing=False):
            self.assertEqual(key, self.key.read_bytes())
            if command == "snapshots":
                return json.dumps(self.entries)
            if command == "dump":
                return json.dumps(self.config)
            if command == "restore":
                target = next(item for item in mounts if "dst=/out/state" in item)
                path = Path(target.split("src=")[1].split(",dst=")[0])
                (path / "hospital.json").write_text(json.dumps(self.config), encoding="utf-8")
                (path / "credentials.enc").write_bytes(original)
                for folder in ("keys", "trust", "data"):
                    (path / folder).mkdir()
            if command == "check":
                self.assertIn("--read-data", args)
            return ""

        with (
            patch.object(recovery, "docker", side_effect=docker),
            patch.object(recovery, "restic", side_effect=restic),
        ):
            installer.main(["--directory", str(self.state), "backup", str(self.repo)])
            self.assertEqual((self.repo / "complete").read_text().strip(), self.snapshot)
            installer.main(["--directory", str(self.clone), "restore", str(self.repo)])
        new = json.loads((self.clone / "hospital.json").read_text(encoding="utf-8"))
        self.assertNotEqual(new["project"], self.project)
        self.assertTrue((self.clone / "keys" / recovery.MOUNT_MARKER).is_file())
        self.assertEqual(
            installer.vault.credentials(self.clone, new),
            installer.vault.credentials(self.state, self.config),
        )
        self.assertEqual(original, (self.state / "credentials.enc").read_bytes())

    def test_cleanup_is_limited_to_new_volumes_after_failure(self):
        self.repo.mkdir()
        (self.repo / "complete").write_text(self.snapshot, encoding="ascii")
        with (
            patch.object(
                recovery, "snapshot", return_value=(self.snapshot, self.config, self.labels)
            ),
            patch.object(recovery, "docker", return_value="") as docker,
            patch.object(recovery, "restic", side_effect=ValueError("verification failed")),
        ):
            with self.assertRaisesRegex(ValueError, "verification failed"):
                recovery.restore(self.clone, self.repo, installer.vault)
        self.assertFalse(self.clone.exists())
        created = {
            call.args[-1] for call in docker.call_args_list if call.args[:2] == ("volume", "create")
        }
        self.assertEqual(len(created), len(self.labels))
        self.assertEqual(docker.call_args.args[:2], ("volume", "rm"))
        self.assertEqual(set(docker.call_args.args[2:]), created)
        self.assertTrue(all(self.project not in name for name in created))
