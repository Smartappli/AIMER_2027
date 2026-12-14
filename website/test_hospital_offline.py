import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from tools import hospital_offline as offline
from tools import install_hospital as installer


class OfflineTests(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state = self.home / "site"
        self.state.mkdir()
        self.kit = self.home / "transfer"
        self.image = "sha256:" + "a" * 64
        self.revision = "b" * 40
        self.platform = "linux/amd64"
        self.refs = {"worker": "aimer-example-12345678-worker"}

    def export(self):
        def save(command, **kwargs):
            Path(command[4]).write_bytes(b"synthetic archive")

        with (
            patch.object(offline, "inspect", return_value=(self.image, self.platform)),
            patch.object(subprocess, "run", side_effect=save),
        ):
            offline.export(self.kit, self.revision, self.refs)
        data = (self.kit / offline.MANIFEST).read_bytes()
        self.assertNotIn(b"aimer-example", data)
        return hashlib.sha256(data).hexdigest()

    def test_only_service_ids_are_transferred_and_local_images_are_required(self):
        run = Mock(
            return_value=json.dumps(
                {
                    "services": {
                        "worker": {"environment": {"TOKEN": "private"}},
                        "portal": {"image": "custom:tag"},
                    }
                }
            )
        )
        refs = offline.services(run, {"project": "example"})
        self.assertEqual(refs, {"worker": "example-worker", "portal": "custom:tag"})
        checksum = self.export()
        with (
            patch.object(subprocess, "check_output", side_effect=[self.platform, ""]),
            patch.object(subprocess, "run") as docker,
            patch.object(offline, "inspect", return_value=(self.image, self.platform)),
        ):
            offline.load(self.kit, self.revision, self.refs, checksum, self.state, installer)
        self.assertEqual(docker.call_count, 2)
        service = json.loads((self.state / offline.OVERRIDE).read_bytes())["services"]["worker"]
        self.assertEqual(service, {"image": offline.tag(self.image), "pull_policy": "never"})
        with (
            patch.object(subprocess, "check_output", side_effect=[self.platform, ""]),
            patch.object(subprocess, "run") as docker,
            patch.object(offline, "inspect", return_value=(self.image, self.platform)),
            patch.object(installer, "write_private") as write,
        ):
            offline.load(self.kit, self.revision, self.refs, checksum, self.state, installer)
            write.assert_not_called()
            self.assertEqual(docker.call_args.args[0][:3], ["docker", "image", "tag"])

    def test_reimport_rejects_a_different_kit_even_if_its_hash_is_valid(self):
        checksum = self.export()
        document = (self.kit / offline.MANIFEST).read_bytes()
        manifest = json.loads(document)
        (self.state / offline.OVERRIDE).write_text(json.dumps(offline.override(manifest["images"])))
        (self.state / offline.MANIFEST).write_bytes(document)
        with patch.object(subprocess, "run") as docker:
            with self.assertRaisesRegex(ValueError, "Untrusted"):
                offline.load(self.kit, self.revision, self.refs, "invalid", self.state, installer)
            other = json.dumps(manifest | {"sha256": "e" * 64}).encode()
            (self.kit / offline.MANIFEST).write_bytes(other)
            with self.assertRaisesRegex(ValueError, "originally registered"):
                offline.load(
                    self.kit,
                    self.revision,
                    self.refs,
                    hashlib.sha256(other).hexdigest(),
                    self.state,
                    installer,
                )
            docker.assert_not_called()
        self.assertEqual((self.state / offline.MANIFEST).read_bytes(), document)
        self.assertNotEqual(hashlib.sha256(other).hexdigest(), checksum)

    def test_rejects_bad_manifest_or_content_before_docker_load(self):
        checksum = self.export()
        with (
            patch.object(subprocess, "run") as load,
            patch.object(subprocess, "check_output", return_value=self.platform) as host,
        ):
            for revision, refs, expected in (
                (self.revision, self.refs, "untrusted"),
                ("new", self.refs, checksum),
                (self.revision, {}, checksum),
            ):
                with self.assertRaises(ValueError):
                    offline.load(self.kit, revision, refs, expected, self.state, installer)
            host.return_value = "linux/arm64"
            with self.assertRaisesRegex(ValueError, "architecture"):
                offline.load(self.kit, self.revision, self.refs, checksum, self.state, installer)
            host.return_value = self.platform
            (self.kit / "images.tar").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "verification"):
                offline.load(self.kit, self.revision, self.refs, checksum, self.state, installer)
            load.assert_not_called()
        self.assertEqual(list(self.state.iterdir()), [])

    def test_existing_tags_are_never_replaced(self):
        manifest = {"images": {"worker": self.image}, "platform": self.platform}
        with (
            patch.object(offline, "inspect", return_value=(self.image, self.platform)),
            patch.object(subprocess, "check_output", return_value="other"),
            patch.object(subprocess, "run") as tag,
        ):
            with self.assertRaisesRegex(ValueError, "different local image"):
                offline.check_images(manifest, register=True)
            tag.assert_not_called()
        with (
            patch.object(offline, "inspect", return_value=("other", self.platform)),
            self.assertRaisesRegex(ValueError, "Reimport"),
        ):
            offline.check_images(manifest)

    def test_up_skips_build_and_pull(self):
        for folder in ("data", "trust"):
            (self.state / folder).mkdir()
        config = {
            "mode": "node",
            "site": "demo",
            "node": "test",
            "project": "aimer-demo-12345678",
            "host": "demo.example.org",
            "portal": "https://demo.example.org",
        }
        manifest = {
            "images": {"worker": self.image},
            "version": 1,
            "tree": self.revision,
            "platform": self.platform,
        }
        for path, data in (
            (installer.CONFIG, config),
            (offline.MANIFEST, manifest),
            (offline.OVERRIDE, offline.override(manifest["images"])),
        ):
            (self.state / path).write_text(json.dumps(data))
        (self.state / "settings.env").touch()
        with (
            patch.object(
                installer.vault, "credentials", return_value={"worker-token": "synthetic"}
            ),
            patch.object(offline, "tree", return_value=self.revision),
            patch.object(offline, "services", return_value=self.refs),
            patch.object(offline, "check_images") as checked,
            patch.object(subprocess, "run") as run,
        ):
            run.return_value.stdout = "linux"
            installer.operate(self.state, "up")
        checked.assert_called_once_with(manifest)
        commands = [call.args[0] for call in run.call_args_list]
        self.assertFalse(any("build" in cmd for cmd in commands))
        self.assertTrue(any("--no-build" in cmd and "never" in cmd for cmd in commands))
