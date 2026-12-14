import io
import json
import os
import re
import secrets
import tempfile
import threading
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import certifi
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings

from accounts.models import User
from tools import hospital_wizard, install_hospital
from tools.fixtures.medical_kms import FixtureKMS, provision
from website import record_keys
from website.models import Client, Domain


class InstallerTests(SimpleTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state = self.root / "North Hospital"
        self.key = self.root / ".operator" / "installer.key"
        self.enterContext(patch("tools.hospital_credentials.key_path", return_value=self.key))
        self.out = self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(io.StringIO()))

    def cli(self, *args):
        install_hospital.main(["--directory", str(self.state), *args])

    def test_wizard_roots_record_explicit_aliases_once_at_startup(self):
        default_home = self.root / "home"
        default_home.mkdir()
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(Path, "home", return_value=default_home),
        ):
            self.assertEqual(hospital_wizard.allowed_roots(), {default_home: default_home})
        for invalid in ("", "relative", str(self.root / "missing")):
            with (
                patch.dict(os.environ, {"AIMER_INSTALLER_ROOTS": invalid}),
                self.assertRaises(ValueError),
            ):
                hospital_wizard.allowed_roots()
        original = self.root / "original"
        original.mkdir()
        alias = self.root / "approved-alias"
        try:
            alias.symlink_to(original, target_is_directory=True)
        except OSError:
            self.skipTest("Creating a directory symlink requires a Windows privilege")
        with patch.dict(os.environ, {"AIMER_INSTALLER_ROOTS": str(alias)}):
            approved = hospital_wizard.allowed_roots()
        target = original / "new hospital"
        self.assertEqual(hospital_wizard.directory(str(alias / target.name), approved), target)
        self.assertEqual(hospital_wizard.directory(str(target), approved), target)
        self.assertEqual(hospital_wizard.browse("", False, approved)["roots"], [str(original)])
        alias.unlink()
        alternate = self.root / "second"
        alternate.mkdir()
        alias.symlink_to(alternate, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "approved"):
            hospital_wizard.directory(str(alias / target.name), approved)

    def test_operator_input_is_validated_before_writing_credentials(self):
        defaults = dict(
            command="standalone",
            site="north",
            node_id=None,
            data_dir=None,
            domain="hospital.example",
            name="North",
            admin_email="admin@example.test",
            owner_email="owner@example.test",
            port=8000,
            gateway_port=8002,
            ca_file=None,
        )
        for field, value in (
            ("site", "pg-archive"),
            ("site", "www"),
            ("site", "A" * 51),
            ("node_id", "!"),
            ("data_dir", self.root / "missing"),
            ("domain", "bad host"),
            ("domain", "internal"),
            ("name", ""),
            ("port", 8002),
            ("owner_email", "invalid"),
        ):
            with self.subTest(field, value=value), self.assertRaises(install_hospital.InputError):
                install_hospital.configure(self.state, Namespace(**(defaults | {field: value})))
        for origin in (
            "https://north.example:99999",
            "https://north.example:0",
            "https://north.example#here",
            "https://north.example?other=1",
        ):
            with self.subTest(origin), self.assertRaises(install_hospital.InputError):
                install_hospital.configuration(
                    Namespace(**(defaults | {"command": "node", "portal": origin}))
                )
        args = Namespace(**defaults)
        dataset = self.root / "images"
        dataset.mkdir()
        detour = self.root / "entry"
        detour.mkdir()
        for path, fields in (
            (install_hospital.ROOT / "private", {}),
            (self.state, {"data_dir": self.root}),
            (detour / ".." / "images" / "installation", {"data_dir": dataset}),
            (self.state, {"ca_file": self.root / "missing.pem"}),
        ):
            with self.subTest(path, fields=fields), self.assertRaises(install_hospital.InputError):
                install_hospital.configure(path, Namespace(**(defaults | fields)))
        self.assertFalse(self.state.exists())
        ca_bundle = Path(certifi.where()).read_bytes()
        encrypted_key = Ed25519PrivateKey.generate().private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(secrets.token_bytes(32)),
        )
        for name, body in (
            ("bundle.key", ca_bundle),
            ("mixed.pem", ca_bundle + encrypted_key),
        ):
            args.ca_file = self.root / name
            args.ca_file.write_bytes(body)
            with self.assertRaises(install_hospital.InputError):
                install_hospital.configure(self.state, args)
            self.assertFalse(self.state.exists())
        args.ca_file = Path(certifi.where())
        install_hospital.configure(self.state, args)
        config = json.loads((self.state / "hospital.json").read_text())
        self.assertEqual(
            install_hospital.workshop_url(config), "https://north.hospital.example/workshop/"
        )
        ingress = (self.state / "ingress.nginx.conf.example").read_text()
        self.assertIn(
            "server_name hospital.example north.hospital.example *.north.hospital.example;", ingress
        )
        log_format = re.search(r"^log_format (\S+) ([^;]+);", ingress, re.MULTILINE)
        assert log_format is not None, "Missing access-log format in generated configuration"
        format_name, log_fields = log_format.groups()
        self.assertEqual(format_name, "aimer_north.hospital.example")
        self.assertEqual(
            set(re.findall(r"\$(\w+)", log_fields)),
            {
                "time_iso8601",
                "request_id",
                "request_method",
                "status",
                "body_bytes_sent",
                "request_time",
            },
        )
        self.assertIn(f"access_log /var/log/nginx/aimer-access.log {format_name};", ingress)
        self.assertEqual(ingress.count("access_log "), 1)
        self.assertEqual((self.state / "trust/ca.pem").read_bytes(), args.ca_file.read_bytes())
        (self.state / "compose.local.yaml").write_text("services: {}\n")
        with patch("subprocess.run") as run:
            install_hospital.compose(self.state, config)("config", "--quiet")
            self.assertIn(str(self.state / "compose.local.yaml"), run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["env"]["SITE_CA"], "/trust/ca.pem")
        with install_hospital.exclusive_change(self.state):
            with self.assertRaisesRegex(ValueError, "already"):
                install_hospital.operate(self.state, "up")
        with (
            patch("subprocess.run", return_value=Mock(stdout="windows")),
            self.assertRaisesRegex(ValueError, "Linux"),
        ):
            install_hospital.operate(self.state, "up")
        with patch("tools.hospital_wizard.launch") as launch:
            install_hospital.main(["gui"])
            launch.assert_called_once()

    def test_file_picker_and_sanitized_wizard_failures(self):
        import subprocess

        (self.root / "folder").mkdir()
        for name in ("trust.pem", ".private.pem", "worker.token"):
            (self.root / name).touch()
        roots = hospital_wizard.root_aliases((self.root,))
        files = hospital_wizard.browse(str(self.root / "not-yet-created"), True, roots)
        self.assertEqual([row["name"] for row in files["entries"]], ["folder", "trust.pem"])
        self.assertEqual(len(hospital_wizard.browse(str(self.root), False, roots)["entries"]), 1)
        self.assertEqual(files["parent"], str(self.root))
        self.assertEqual(files["roots"], [str(self.root)])
        operator_key = self.root / "operator.pem"
        operator_key.touch()
        with patch.object(hospital_wizard.vault, "key_path", return_value=operator_key):
            with self.assertRaisesRegex(ValueError, "reserved"):
                hospital_wizard.directory(str(operator_key), roots)
            visible = hospital_wizard.browse(str(self.root), True, roots)["entries"]
            self.assertNotIn(operator_key.name, [item["name"] for item in visible])
        with self.assertRaisesRegex(ValueError, "approved"):
            hospital_wizard.directory(str(self.root.parent), roots)
        with self.assertRaises(ValueError):
            hospital_wizard.directory("relative-folder", roots)
        operation = Mock()
        wizard = hospital_wizard.Installation(
            install_hospital.configure, operation, install_hospital.workshop_url, roots
        )
        with self.assertRaises(ValueError):
            wizard.start({"mode": "unknown", "directory": str(self.state)})
        for error, expected in (
            (subprocess.CalledProcessError(1, ["private"]), "Docker (exit 1)"),
            (ValueError("Invalid address"), "Invalid address"),
            (RuntimeError("private"), "RuntimeError"),
        ):
            operation.side_effect = error
            wizard.install(self.state, False)
            self.assertEqual(wizard.snapshot()["error"], expected)
        args = Namespace(
            command="node",
            site="north",
            portal="https://north.example",
            data_dir=None,
            node_id=None,
            ca_file=None,
            token_file=None,
        )
        with (
            patch("tools.install_hospital.getpass", return_value="invalid token"),
            self.assertRaises(install_hospital.InputError),
        ):
            install_hospital.configure(self.state, args)
        with patch("tools.install_hospital.getpass", return_value="issued"):
            install_hospital.configure(self.state, args)
        with self.assertRaisesRegex(ValueError, "portal host"):
            wizard.start({"mode": "resume", "directory": str(self.state), "medical": True})

    def standalone(self):
        self.cli(
            "standalone",
            "--site",
            "north-hospital",
            "--name",
            "North Hospital",
            "--domain",
            "localhost",
            "--admin-email",
            "admin@example.test",
            "--owner-email",
            "owner@example.test",
            "--configure-only",
        )

    def test_inference_commands_use_the_selected_hospital_for_models_status_and_backfill(self):
        self.standalone()
        with patch("tools.install_hospital.subprocess.run") as docker:
            self.cli("inference", "install", "medgemma2:26b", "bge-m3:567m")
            self.cli("inference", "status")
            self.cli("inference", "sync-embeddings")
        calls = [c.args[0] for c in docker.call_args_list]
        self.assertEqual(len(calls), 5)
        project = json.loads((self.state / "hospital.json").read_text(encoding="utf-8"))["project"]
        for cmd in calls:
            self.assertEqual(cmd[cmd.index("--project-name") + 1], project)
            self.assertEqual(cmd[cmd.index("--env-file") + 1], str(self.state / "settings.env"))
        self.assertEqual(
            calls[0][-6:], ["--profile", "local-generation", "up", "-d", "--wait", "ollama"]
        )
        self.assertEqual(
            [cmd[-2:] for cmd in calls[1:3]], [["pull", "medgemma2:26b"], ["pull", "bge-m3:567m"]]
        )
        self.assertEqual(calls[3][-4:-1], ["knowledge", "python", "-c"])
        self.assertIn("/generation/status", calls[3][-1])
        self.assertEqual(
            calls[4][-4:], ["portal", "python", "manage.py", "sync_workspace_knowledge"]
        )

    def test_prepare_resume_and_stop_preserve_per_site_secrets_and_storage(self):
        self.standalone()
        config = json.loads((self.state / "hospital.json").read_text())
        values = install_hospital.vault.credentials(self.state, config)
        token = values["worker-token"]
        self.assertNotEqual(values["admin-password"], values["owner-password"])
        for name in ("worker.token", "workers.json", "admin.password", "owner.password"):
            self.assertFalse((self.state / name).exists())
        for item in self.state.iterdir():
            if item.is_file():
                self.assertNotIn(token.encode(), item.read_bytes())
                self.assertNotIn(values["POSTGRES_PASSWORD"].encode(), item.read_bytes())
        self.assertNotIn(token, self.out.getvalue())
        with self.assertRaises(SystemExit):
            self.standalone()
        self.assertEqual(install_hospital.vault.credentials(self.state, config), values)
        if os.name == "posix":
            self.assertEqual((self.state / "settings.env").stat().st_mode & 0o777, 0o600)
        with (
            patch.dict(
                os.environ, {"POSTGRES_PASSWORD": "from-shell", "COMPOSE_PROFILES": "unrelated"}
            ),
            patch("subprocess.run") as run,
        ):
            run.return_value.stdout = "linux"
            self.cli("up")
            commands = [c.args[0] for c in run.call_args_list]
            self.assertTrue(any("migrate_schemas" in cmd for cmd in commands))
            self.assertTrue(any("initialize_workshop" in cmd for cmd in commands))
            self.assertTrue(any("--probe" in cmd for cmd in commands))
            env = run.call_args_list[-1].kwargs["env"]
            self.assertEqual(env["POSTGRES_PASSWORD"], values["POSTGRES_PASSWORD"])
            self.assertEqual(env["AIMER_SITE_WORKER_TOKEN"], token)
            self.assertEqual(json.loads(env["AIMER_SITE_WORKER_MAP"]), {"north_hospital": token})
            self.assertNotIn("COMPOSE_PROFILES", env)
            self.assertEqual(env["SITE_HOST"], "north-hospital.localhost")
            self.cli("check", "--medical")
            self.assertIn("--medical", run.call_args.args[0])
            self.cli("status")
            self.assertEqual(run.call_args.args[0][-2:], ["ps", "--all"])
            self.cli("stop")
            self.assertEqual(run.call_args.args[0][-1], "stop")

    def test_existing_encrypted_vault_gains_independent_stable_runtime_credentials(self):
        vault = install_hospital.vault
        self.standalone()
        config = json.loads((self.state / "hospital.json").read_text())
        legacy = vault.credentials(self.state, config)
        for key in vault.RUNTIME_KEYS:
            legacy.pop(key)
        legacy.update({key: "retired-" + key for key in vault.RETIRED_KEYS})
        vault.seal(self.state, config, legacy)
        with patch("subprocess.run") as docker:
            install_hospital.compose(self.state, config)("config", "--quiet")
            self.assertTrue(vault.RETIRED_KEYS.isdisjoint(docker.call_args.kwargs["env"]))
        upgraded = vault.credentials(self.state, config)
        self.assertEqual({k: upgraded[k] for k in legacy}, legacy)
        additions = {upgraded[k] for k in vault.RUNTIME_KEYS}
        self.assertEqual(len(additions), len(vault.RUNTIME_KEYS))
        self.assertTrue(additions.isdisjoint(legacy.values()))
        install_hospital.compose(self.state, config)
        self.assertEqual(vault.credentials(self.state, config), upgraded)

    def test_migration_authenticates_the_copy_before_retiring_legacy_secrets(self):
        vault = install_hospital.vault
        self.standalone()
        config = json.loads((self.state / "hospital.json").read_text())
        original = vault.credentials(self.state, config)
        # A legacy installation predates the dedicated runtime credentials.
        for name in vault.RUNTIME_KEYS:
            original.pop(name)
        (self.state / vault.VAULT).unlink()
        for name, filename in vault.LEGACY_FILES.items():
            (self.state / filename).write_text(original[name] + "\n")
        with (self.state / "settings.env").open("a") as stream:
            for name in vault.SERVICE_KEYS:
                stream.write(f"{name}={original[name]}\n")
            stream.write("WORKER_CUSTOM=kept\n")
        workers = self.state / "workers.json"
        workers.write_text(json.dumps({"north_hospital": original["worker-token"]}))
        self.cli("migrate-credentials")
        self.cli("migrate-credentials")
        self.assertEqual(vault.credentials(self.state, config), original)
        self.assertIn("WORKER_CUSTOM=kept", (self.state / "settings.env").read_text())
        self.assertFalse(workers.exists())
        for filename in vault.LEGACY_FILES.values():
            self.assertFalse((self.state / filename).exists())
        with self.assertRaises(SystemExit):
            self.cli("credential", "admin-password")
        with patch.object(self.out, "isatty", return_value=True):
            self.cli("credential", "admin-password")
        self.assertTrue(self.out.getvalue().rstrip().endswith(original["admin-password"]))
        with self.assertRaisesRegex(ValueError, "does not match"):
            vault.credentials(self.state, config | {"project": "another-hospital"})
        self.key.unlink()
        with self.assertRaisesRegex(ValueError, "Restore"):
            vault.credentials(self.state, config)
        self.assertFalse(self.key.exists())

    def test_legacy_migration_preserves_sources_on_conflicts(self):
        vault = install_hospital.vault
        self.standalone()
        config = json.loads((self.state / "hospital.json").read_text())
        sealed = (self.state / vault.VAULT).read_bytes()
        source = self.state / "worker.token"
        source.write_text("different-test-value")
        with self.assertRaisesRegex(ValueError, "differ"):
            vault.migrate(self.state, config)
        self.assertEqual(source.read_text(), "different-test-value")
        source.unlink()
        workers = self.state / "workers.json"
        workers.write_text(json.dumps({"other": "test"}))
        with self.assertRaisesRegex(ValueError, "map"):
            vault.migrate(self.state, config)
        self.assertTrue(workers.exists())
        self.assertEqual((self.state / vault.VAULT).read_bytes(), sealed)

    def test_environment_parser_validates_optional_settings_before_migration(self):
        vault = install_hospital.vault
        env = self.root / "settings.env"
        env.write_text(
            "# local choices\nexport SMTP_PASSWORD='space $ allowed'\nLANGFUSE_SECRET_KEY=\nMLFLOW_TRACKING_URI=https://tracking.example/test?view=research\n"
        )
        public, protected = vault.split_environment(env)
        self.assertEqual(public, ["# local choices\n"])
        self.assertEqual(protected["SMTP_PASSWORD"], "space $ allowed")
        self.assertEqual(protected["LANGFUSE_SECRET_KEY"], "")
        self.assertIn("MLFLOW_TRACKING_URI", protected)
        for content, reason in (
            ("CUSTOM_TOKEN=sample", "secret manager"),
            ("SMTP_PASSWORD=one\nSMTP_PASSWORD=two", "duplicate"),
            ('SMTP_PASSWORD="$UNSET"', "literal"),
        ):
            with self.subTest(reason=reason):
                env.write_text(content)
                with self.assertRaisesRegex(ValueError, reason):
                    vault.split_environment(env)
                self.assertEqual(env.read_text(), content)

    def test_incomplete_or_damaged_node_credentials_are_refused(self):
        vault = install_hospital.vault
        self.state.mkdir()
        config = {"mode": "node", "project": "test-node", "site": "north"}
        with self.assertRaisesRegex(ValueError, "migrate"):
            vault.credentials(self.state, config)
        (self.state / vault.VAULT).write_bytes(b"unfinished")
        with self.assertRaisesRegex(ValueError, "Invalid"):
            vault.credentials(self.state, config)
        for values in ({}, {"worker-token": ""}, {"worker-token": "value", "unknown": "setting"}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                vault.validate_values(config, values)
        self.key.parent.mkdir()
        with open(self.key, "xb", opener=install_hospital.private_opener) as stream:
            stream.write(b"too short")
        with self.assertRaisesRegex(ValueError, "32 raw bytes"):
            vault.operator_key()
        if os.name == "posix":
            self.key.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "0600"):
                vault.operator_key()
        for unsafe in (self.key.parent, self.root):
            with self.subTest(unsafe=unsafe), self.assertRaisesRegex(ValueError, "outside"):
                vault.check_key_location(self.state, config | {"data": str(unsafe)})

    def test_optional_compose_credentials_move_to_the_vault_and_can_be_changed(self):
        vault = install_hospital.vault
        self.standalone()
        config = json.loads((self.state / "hospital.json").read_text())
        env_file = self.state / "settings.env"
        with env_file.open("a") as stream:
            stream.write("SMTP_PASSWORD='original test value'\n")
            stream.write("LANGFUSE_SECRET_KEY=sample-value\n")
            stream.write("FLOWER_ADDRESS=coordinator.example:443\n")
        with self.assertRaisesRegex(ValueError, "migrate-credentials"):
            install_hospital.compose(self.state, config)
        self.cli("migrate-credentials")
        self.cli("migrate-credentials")
        public = env_file.read_text()
        self.assertIn("FLOWER_ADDRESS=coordinator.example:443", public)
        self.assertNotIn("SMTP_PASSWORD", public)
        self.assertNotIn("sample-value", public)
        values = vault.credentials(self.state, config)
        self.assertEqual(values["SMTP_PASSWORD"], "original test value")
        self.assertEqual(values["LANGFUSE_SECRET_KEY"], "sample-value")
        with (
            patch("sys.stdin.isatty", return_value=True),
            patch("tools.install_hospital.getpass", return_value="rotated credential"),
        ):
            self.cli("credential-set", "SMTP_PASSWORD")
        with patch("subprocess.run") as run:
            install_hospital.compose(self.state, config)("config", "--quiet")
            self.assertEqual(run.call_args.kwargs["env"]["SMTP_PASSWORD"], "rotated credential")
        self.assertNotIn("rotated credential", self.out.getvalue())

    def test_node_preflight_precedes_start_and_cannot_acquire_a_job(self):
        token_file = self.root / "issued.token"
        token_file.write_text("test-only-token")
        datasets = self.root / "datasets"
        datasets.mkdir()
        flags = [
            "node",
            "--site",
            "north-hospital",
            "--token-file",
            str(token_file),
            "--data-dir",
            str(datasets),
        ]
        for invalid in (
            "http://north-hospital.example",
            "https://other.example",
            "https://user@north-hospital.example",
            "https://north-hospital.example/path",
        ):
            with self.subTest(invalid), self.assertRaises(SystemExit):
                self.cli(*flags, "--portal", invalid, "--configure-only")
        self.assertFalse(self.state.exists())
        self.cli(*flags, "--portal", "https://north-hospital.example:8443", "--configure-only")
        self.assertFalse((self.state / "admin.password").exists())
        self.assertFalse((self.state / "workers.json").exists())
        with self.assertRaises(SystemExit):
            self.cli("check", "--medical")
        with patch("subprocess.run") as run:
            run.return_value.stdout = "linux"
            self.cli("up")
            calls = [c.args[0] for c in run.call_args_list]
            probe = next(i for i, cmd in enumerate(calls) if "--probe" in cmd)
            start = next(i for i, cmd in enumerate(calls) if cmd[-3:] == ["up", "-d", "worker"])
            self.assertLess(probe, start)
            self.assertFalse(any("portal" in cmd or "bootstrap" in cmd for cmd in calls))
            self.assertEqual(
                run.call_args.kwargs["env"]["SITE_PORTAL_URL"],
                "https://north-hospital.example:8443",
            )
            self.assertNotIn("test-only-token", str(calls) + self.out.getvalue())

    def test_wizard_protects_session_prepares_and_resumes_with_the_same_identity(self):
        started = threading.Event()
        finish = threading.Event()

        def operate(state, action, medical, progress):
            self.assertEqual(state, self.state.resolve())
            progress("verify")
            started.set()
            finish.wait(5)

        server, link = hospital_wizard.make_server(
            install_hospital.configure,
            operate,
            install_hospital.workshop_url,
            roots=(self.root.resolve(),),
        )
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        origin, key = link.split("/#")
        headers = {
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "Origin": origin,
        }

        def api(path, body=None, **extra):
            req = Request(
                origin + path,
                headers=headers | extra,
                data=None if body is None else json.dumps(body).encode(),
            )
            with urlopen(req, timeout=5) as response:
                return json.load(response)

        with self.assertRaises(HTTPError) as denied:
            api("/api/status", Authorization="")
        self.assertEqual(denied.exception.code, 403)
        with self.assertRaises(HTTPError):
            api("/api/install", {}, Origin="https://other.example")
        with self.assertRaises(HTTPError):
            api("/api/status", Host="other.example")
        for path, body in (
            ("/unknown", None),
            ("/unknown", {}),
            ("/api/install", []),
            ("/api/install", {}),
        ):
            with self.subTest(path, body=body), self.assertRaises(HTTPError):
                api(path, body)
        with self.assertRaises(HTTPError) as bad:
            api("/api/install", {}, **{"Content-Type": "text/plain"})
        self.assertEqual(bad.exception.code, 400)
        with urlopen(origin, timeout=5) as response:
            self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])
        self.assertIn("directory", api("/api/defaults"))
        self.assertEqual(
            api("/api/browse", {"path": str(self.root)})["path"], str(self.root.resolve())
        )
        data = {
            "mode": "node",
            "site": "north-hospital",
            "directory": str(self.state),
            "portal": "https://north-hospital.example",
            "token": "test-issued",
            "prepare": True,
        }
        with self.assertRaises(HTTPError) as denied:
            api("/api/preflight", data, Authorization="")
        self.assertEqual(denied.exception.code, 403)
        with self.assertRaises(HTTPError):
            api("/api/preflight", data | {"directory": str(self.root.parent)})
        with (
            patch("tools.hospital_doctor.docker", side_effect=OSError("private diagnostic")),
            patch("tools.hospital_doctor.tls") as tls,
        ):
            report = api("/api/preflight", data | {"online": True})
            self.assertEqual(report, {"failed": ["compose", "engine"]})
            tls.assert_not_called()
            with self.assertRaises(HTTPError) as blocked:
                api("/api/install", data | {"prepare": False})
            self.assertEqual(blocked.exception.code, 409)
            self.assertEqual(json.load(blocked.exception), report)
            self.assertFalse(self.state.exists())
            self.assertEqual(api("/api/status")["status"], "idle")
            prepared = api("/api/install", data)
        self.assertEqual(prepared["status"], "prepared")
        self.assertNotIn("test-issued", str(prepared))
        config = json.loads((self.state / "hospital.json").read_text())
        self.assertEqual(
            install_hospital.vault.credentials(self.state, config)["worker-token"], "test-issued"
        )
        resume = {"mode": "resume", "directory": str(self.state)}
        api("/api/install", resume)
        self.assertTrue(started.wait(5))
        try:
            self.assertIn("verify", api("/api/status")["phases"])
            with self.assertRaises(HTTPError):
                api("/api/install", resume)
        finally:
            finish.set()


class HospitalBootstrapTests(TestCase):
    def test_bootstrap_twice_and_verify_enrolled_keys_without_resetting_an_account(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        password = root / "password"
        password.write_text("temporary-bootstrap-password")
        self.addCleanup(Client.deactivate)
        options = dict(
            email="admin@example.test",
            hospital="north-hospital",
            hospital_name="North Hospital",
            owner_email="owner@example.test",
            owner_password_file=password,
            admin_password_file=password,
            stdout=io.StringIO(),
        )
        raw = self.enterContext(
            patch("website.management.commands.initialize_workshop.client")
        ).return_value.raw
        raw.get_bucket_versioning.return_value = {}
        call_command("initialize_workshop", **options)
        raw.put_bucket_versioning.assert_called_once()
        site = Client.objects.get(schema_name="north_hospital")
        self.assertEqual(site.get_primary_domain().domain, "north-hospital.localhost")
        self.assertNotEqual(site.owner_id, Client.objects.get(schema_name="public").owner_id)
        password.write_text("different-initial-password")
        raw.get_bucket_versioning.return_value = {"Status": "Enabled"}
        call_command("initialize_workshop", **options)
        self.assertEqual(Domain.objects.filter(tenant=site).count(), 1)
        self.assertTrue(
            User.objects.get(pk=site.owner_id).check_password("temporary-bootstrap-password")
        )
        with self.assertRaises(CommandError):
            call_command("initialize_workshop", **(options | {"owner_email": "other@example.test"}))
        self.enterContext(
            patch("website.management.commands.check_hospital.client")
        ).return_value.raw = raw
        with self.assertRaises(CommandError):
            call_command("check_hospital", "unknown")
        with (
            override_settings(MEDICAL_KEYRING=""),
            self.assertRaises(ImproperlyConfigured) as missing,
        ):
            call_command("check_hospital", "north-hospital", medical=True, stdout=io.StringIO())
        self.assertIn("registry", str(missing.exception))
        with self.assertRaises(CommandError):
            call_command("initialize_workshop", **(options | {"email": "other-admin@example.test"}))
        with self.assertRaises(CommandError):
            call_command("initialize_workshop", **(options | {"hospital": "www"}))
        with self.assertRaises(CommandError):
            call_command(
                "initialize_workshop",
                **(options | {"hospital": "south", "owner_email": options["email"]}),
            )
        raw.get_bucket_versioning.return_value = {"Status": "Suspended"}
        with self.assertRaisesRegex(CommandError, "versioning"):
            call_command("check_hospital", "north-hospital", stdout=io.StringIO())
        raw.get_bucket_versioning.return_value = {"Status": "Enabled"}
        call_command("check_hospital", "north-hospital", stdout=io.StringIO())
        password.write_text("")
        with self.assertRaisesRegex(CommandError, "empty"):
            call_command(
                "initialize_workshop",
                **(options | {"hospital": "west", "owner_email": "west@example.test"}),
            )
        self.assertFalse(Client.objects.filter(schema_name="west").exists())
        registry = provision(root / "test-kms", [str(site.pk)])
        with (
            override_settings(MEDICAL_KEYRING=str(registry)),
            patch.object(record_keys, "kms_client", return_value=FixtureKMS(registry.parent)),
        ):
            call_command("check_hospital", "north-hospital", medical=True, stdout=io.StringIO())
