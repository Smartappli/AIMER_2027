import io
import json
import tempfile
from contextlib import nullcontext, redirect_stdout
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from tools import hospital_maintenance as maintenance


class MaintenanceTests(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.state = self.home / "site"
        self.state.mkdir()
        self.project = "aimer-example-12345678"
        self.config = {"project": self.project}
        (self.state / "hospital.json").write_text(json.dumps(self.config), encoding="utf-8")
        self.output = self.enterContext(redirect_stdout(io.StringIO()))
        self.installer = Mock(CONFIG="hospital.json")
        self.installer.exclusive_change.return_value = nullcontext()
        self.compose_run = self.installer.compose.return_value
        self.repo = self.home / "backup"

    def test_refuses_wrong_project_active_services_and_custom_mounts(self):
        def remove(project):
            maintenance.uninstall(self.state, project, None, self.installer)

        with self.assertRaisesRegex(ValueError, "confirmation"):
            remove("another")
        self.installer.recovery.stopped.side_effect = ValueError("running")
        with self.assertRaisesRegex(ValueError, "running"):
            remove(self.project)
        (self.state / "compose.local.yaml").touch()
        with self.assertRaisesRegex(ValueError, "Custom"):
            remove(self.project)
        self.compose_run.assert_not_called()

    def test_retains_data_unless_a_new_backup_succeeds(self):
        maintenance.uninstall(self.state, self.project, None, self.installer)
        self.compose_run.assert_called_once_with("--profile", "*", "down")
        self.installer.recovery.backup.assert_not_called()
        self.compose_run.reset_mock()
        self.installer.recovery.backup.side_effect = ValueError("integrity")
        with self.assertRaisesRegex(ValueError, "integrity"):
            maintenance.uninstall(self.state, self.project, self.repo, self.installer)
        self.compose_run.assert_not_called()
        self.installer.recovery.backup.side_effect = None
        maintenance.uninstall(self.state, self.project, self.repo, self.installer)
        self.installer.recovery.source_volumes.assert_called_once_with(self.config)
        self.compose_run.assert_called_once_with("--profile", "*", "down", "--volumes")
        self.assertTrue((self.state / "hospital.json").is_file())

    def test_four_locales_and_session_log_exclude_paths_and_exceptions(self):
        self.installer.main.side_effect = [None, SystemExit("sensitive-debug-output")] * 4
        for index, language in enumerate(maintenance.LANGUAGES):
            with patch("builtins.input", side_effect=["1", "6", "sensitive-debug-path", "9", "0"]):
                maintenance.menu(self.state, language, self.installer)
            text = self.output.getvalue()
            self.assertIn(maintenance.ACTIONS["status"][index], text)
            self.assertIn(maintenance.PROMPTS["failure"][index], text)
            self.assertNotIn("sensitive-debug", text)
            self.output.seek(0)
            self.output.truncate()

    def test_guided_removal_requires_an_explicit_option_and_project(self):
        with patch(
            "builtins.input",
            side_effect=["10", "", "10", "1", "", "10", "2", self.project, str(self.repo), "0"],
        ):
            maintenance.menu(self.state, "fr", self.installer)
        self.installer.main.assert_called_once_with(
            [
                "--directory",
                str(self.state),
                "uninstall",
                "--confirm-project",
                self.project,
                "--backup-and-remove-volumes",
                str(self.repo),
            ]
        )
