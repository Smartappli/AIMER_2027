import io
import json
import socket
import ssl
import subprocess
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tools import hospital_doctor as doctor
from tools import hospital_wizard
from tools import install_hospital as installer


class DoctorTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.target = self.root / "future" / "hospital"
        self.engine = {"OSType": "linux", "MemTotal": 4096 * doctor.MIB, "Runtimes": {"nvidia": {}}}
        self.run_original = doctor.docker
        self.mock_docker = self.enterContext(patch.object(doctor, "docker"))
        self.mock_docker.side_effect = lambda name, *_: (
            "2.39.0" if name == "compose" else json.dumps(self.engine)
        )
        self.probe = doctor.tls
        self.tls = self.enterContext(patch.object(doctor, "tls"))

    def check(self, *args, fail=False):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            try:
                installer.main(["--directory", str(self.target), "doctor", "--json", *args])
            except SystemExit as exc:
                self.assertTrue(fail)
                self.assertEqual(exc.code, 1)
        result = json.loads(out.getvalue())
        self.assertEqual(result["ok"], not fail)
        return {row["check"]: row for row in result["checks"]}

    def test_node_offline_writes_nothing(self):
        rows = self.check("--node", "--min-memory-mib", "4096")
        self.assertNotIn("portal", rows)
        self.assertIn("nvidia", rows["accelerators"]["detail"])
        self.assertIsNone(rows["network"]["ok"])
        self.tls.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_local_ports_and_existing_destination(self):
        with socket.socket() as busy, socket.socket() as available:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            available.bind(("127.0.0.1", 0))
            first, second = str(busy.getsockname()[1]), str(available.getsockname()[1])
            available.close()
            rows = self.check("--port", first, "--gateway-port", second, fail=True)
            self.assertFalse(rows["portal"]["ok"])
            self.assertTrue(rows["gateway"]["ok"])
        self.target.mkdir(parents=True)
        for port in ("0", "8002", "65536"):
            rows = self.check("--port", port, fail=True)
            self.assertFalse(rows["ports"]["ok"])
            self.assertFalse(rows["destination"]["ok"])

    def test_wizard_rechecks_the_port_before_creating_a_new_site(self):
        wizard = hospital_wizard.Installation(
            installer.configure,
            installer.operate,
            installer.workshop_url,
            hospital_wizard.root_aliases([self.root]),
        )
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            data = dict(mode="standalone", directory=str(self.target), port=port, gateway_port=port)
            self.assertEqual(wizard.inspect(data)["failed"], ["ports"])
            data["gateway_port"] = 8002 if port != 8002 else 8000
            self.assertIn("portal", wizard.start(data))
            self.assertEqual(wizard.inspect(data | {"mode": "node"})["failed"], [])
            with self.assertRaises(ValueError):
                wizard.inspect(data | {"mode": "resume"})
        self.assertEqual(list(self.root.iterdir()), [])

    def test_policies_network_and_engine_errors_are_reported_together(self):
        self.engine["OSType"] = "windows"
        self.tls.side_effect = [OSError("private"), None, None]
        rows = self.check(
            "--node",
            "--online",
            "--min-memory-mib",
            "4097",
            "--min-disk-mib",
            str(2**50),
            fail=True,
        )
        for key in ("memory", "disk", "engine", doctor.ENDPOINTS[0]):
            self.assertFalse(rows[key]["ok"])
        self.assertNotIn("private", str(rows))
        self.assertTrue(rows[doctor.ENDPOINTS[-1]]["ok"])

    def test_missing_prerequisites_and_bounded_commands(self):
        self.mock_docker.side_effect = [
            FileNotFoundError(),
            subprocess.TimeoutExpired("docker", 15),
        ]
        with patch.object(doctor.shutil, "disk_usage", side_effect=OSError):
            rows = self.check("--node", fail=True)
        for key in ("disk", "compose", "engine"):
            self.assertFalse(rows[key]["ok"])
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            installer.main(["--directory", str(self.target), "doctor", "--min-disk-mib", "-1"])

    def test_direct_tls_requires_modern_protocol_and_validates_the_server(self):
        context = ssl.create_default_context()
        with (
            patch.object(ssl, "create_default_context", return_value=context),
            patch.object(socket, "create_connection") as connect,
            patch.object(ssl.SSLContext, "wrap_socket") as handshake,
        ):
            self.probe("pypi.org")
        self.assertGreaterEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)
        connect.assert_called_once_with(("pypi.org", 443), timeout=5)
        self.assertEqual(handshake.call_args.kwargs["server_hostname"], "pypi.org")

    def test_text_output_and_docker_invocation(self):
        out = io.StringIO()
        with redirect_stdout(out):
            installer.main(["--directory", str(self.target), "doctor", "--node"])
        self.assertIn("[OK] engine", out.getvalue())
        self.assertIn("[INFO] network", out.getvalue())
        with patch.object(doctor.subprocess, "run") as process:
            process.return_value.stdout = "5.0\n"
            self.assertEqual(self.run_original("compose", "version"), "5.0")
            self.assertEqual(process.call_args.kwargs["timeout"], 15)
