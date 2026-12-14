"""Exercise the local installer in Chrome with simulated Docker commands."""

import json
import os
import secrets
import socket
import tempfile
import threading
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from tools import hospital_wizard, install_hospital


class InstallerBrowserTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(
            patch(
                "tools.hospital_credentials.key_path",
                return_value=self.root / ".operator" / "installer.key",
            )
        )
        self.attempts = []
        self.docker = self.enterContext(patch("tools.hospital_doctor.docker"))
        self.docker.side_effect = lambda name, *_: (
            "2.39.0" if name == "compose" else '{"OSType":"linux","MemTotal":4294967296}'
        )
        self.unblock = threading.Event()
        self.server, url = hospital_wizard.make_server(
            install_hospital.configure,
            self.operation,
            install_hospital.workshop_url,
            roots=(self.root,),
        )
        self.addCleanup(self.server.server_close)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.unblock.set)
        playwright = self.enterContext(sync_playwright())
        browser = playwright.chromium.launch(
            channel=os.getenv("WORKSHOP_BROWSER_CHANNEL", "chrome") or None
        )
        self.addCleanup(browser.close)
        self.page = browser.new_page(locale="fr", viewport={"width": 390, "height": 844})
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto(url)
        expect(self.page.locator("#directory")).to_have_value(str(self.root / "AIMER" / "hospital"))

    def operation(self, state, action, medical, progress):
        self.attempts.append((action, medical))
        progress("verify")
        if (
            json.loads((state / "hospital.json").read_text())["mode"] == "standalone"
            and len(self.attempts) == 1
        ):
            if not self.unblock.wait(20):
                raise RuntimeError("Browser did not confirm the running state")
            raise OSError("Temporary service interruption")

    def test_local_checks_are_translated_and_exclude_credentials(self):
        page = self.page
        page.get_by_role("radio", name="Nœud de calcul", exact=True).check()
        page.locator("#next").click()
        page.locator("[name=token]").fill(secrets.token_urlsafe(32))
        report = page.locator("#readiness")
        with page.expect_request("**/api/preflight") as request:
            page.locator("#preflight").click()
        self.assertEqual(set(request.value.post_data_json), {"mode", "directory"})
        for language, text in (
            ("fr", "contrôles locaux"),
            ("en", "Local checks passed"),
            ("nl", "lokale controles"),
            ("de", "Lokale Prüfungen"),
        ):
            page.locator("#language").select_option(language)
            expect(report).to_contain_text(text)
        self.docker.side_effect = FileNotFoundError("sensitive diagnostic")
        page.locator("#preflight").click()
        expect(report).to_contain_text("Linux-Container")
        self.assertNotIn("sensitive", report.inner_text())
        page.locator("#directory").fill(str(self.root / "other"))
        expect(report).to_be_empty()
        self.assertFalse(list(self.root.iterdir()))
        self.assertFalse(self.errors)

    def test_occupied_port_can_be_corrected_from_the_report(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 735})
        page.locator("#next").click()
        page.locator("summary").click()
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            port = busy.getsockname()[1]
            portal = page.locator("[name=port]")
            portal.fill(str(port))
            page.locator("[name=gateway_port]").fill("8002" if port != 8002 else "8000")
            page.locator("summary").click()
            page.locator("#preflight").click()
            expect(page.locator("#readiness")).to_contain_text("port du portail")
            button = page.get_by_role("button", name="Modifier le port")
            button.press("Enter")
            expect(portal).to_be_focused()
            portal.fill("8100" if port != 8100 else "8101")
            expect(page.locator("#readiness")).to_be_empty()
            expect(button).to_be_hidden()
        self.assertFalse(list(self.root.iterdir()))
        self.assertFalse(self.errors)

    def test_prepare_portal_and_resume_after_a_failure(self):
        page = self.page
        for language, title in (
            ("en", "Hospital installation"),
            ("nl", "Ziekenhuisinstallatie"),
            ("de", "Krankenhausinstallation"),
            ("fr", "Installation hospitalière"),
        ):
            page.locator("#language").select_option(language)
            expect(page.locator("h1")).to_have_text(title)
        page.get_by_role("button", name="Continuer").click()
        state = self.root / "example"
        page.locator("#directory").fill(str(state))
        for name, value in {
            "name": "Hôpital du Nord",
            "site": "north-hospital",
            "domain": "localhost",
            "admin_email": "admin@example.test",
            "owner_email": "admin@example.test",
        }.items():
            page.locator(f"[name={name}]").fill(value)
        page.locator("#prepare").click()
        expect(page.locator("[name=owner_email]")).to_be_focused()
        self.assertFalse(state.exists())
        page.locator("[name=owner_email]").fill("owner@example.test")
        self.docker.side_effect = FileNotFoundError()
        page.locator("#install").click()
        expect(page.locator("#readiness")).to_contain_text("Démarrez Docker")
        self.assertFalse(state.exists())
        expect(page.locator("#preview")).to_contain_text("owner@example.test")
        expect(page.locator("#action-effect")).to_contain_text("secrets")
        page.locator("#result-title").evaluate("""heading => {
            heading.addEventListener("focus", () => {
                heading.dataset.titleAtFocus = heading.textContent;
            }, {once: true});
        }""")
        page.locator("#prepare").click()
        expect(page.locator("#result-title")).to_have_text("Configuration prête")
        expect(page.locator("#result-title")).to_have_attribute(
            "data-title-at-focus", "Configuration prête"
        )
        initial = (state / install_hospital.vault.VAULT).read_bytes()
        page.reload()
        expect(page.locator("#result-title")).to_have_text("Configuration prête")
        self.assertNotIn("#", page.url)
        page.locator("#apply").click()
        expect(page.locator("#result-title")).to_have_text("Installation en cours")
        self.unblock.set()
        expect(page.locator("#result-title")).to_have_text("L’installation s’est arrêtée")
        page.locator("#apply").click()
        expect(page.locator("#open")).to_have_attribute(
            "href", "http://north-hospital.localhost:8000/workshop/"
        )
        page.locator("#medical-check").click()
        expect(page.locator("#outcome")).to_contain_text("échantillon synthétique")
        self.assertEqual(self.attempts, [("up", False), ("up", False), ("check", True)])
        self.assertEqual((state / install_hospital.vault.VAULT).read_bytes(), initial)
        self.assertFalse(self.errors)

    def test_connect_node_with_folder_picker_and_masked_token(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 844})
        page.get_by_role("radio", name="Nœud de calcul", exact=True).check()
        page.get_by_role("button", name="Continuer").press("Enter")
        expect(page.locator("#form-title")).to_be_focused()
        expect(page.locator("#form-title")).to_have_css("outline-style", "solid")
        expect(page.locator("[name=admin_email]")).to_be_hidden()
        page.locator("[name=site]").fill("north-hospital")
        department = self.root / ("radiologyresearch" * 4)
        department.mkdir()
        page.locator("summary").press("Enter")
        for field_id, label_id in (
            ("directory", "dir-label"),
            ("data_dir", "data-label"),
            ("ca_file", "ca-label"),
        ):
            label = page.locator(f"#{label_id}").inner_text()
            expect(page.locator(f"#{field_id}")).to_have_accessible_name(label)
            expect(page.locator(f"[data-field={field_id}]")).to_have_accessible_name(
                f"Parcourir… {label}"
            )
        directory = page.get_by_role("textbox", name="Dossier privé à créer", exact=True)
        expect(directory).to_have_accessible_description(page.locator("#dir-help").inner_text())
        directory.fill(str(self.root))
        page.get_by_role("button", name="Parcourir… Dossier privé à créer").press("Enter")
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        for area in (dialog, page.locator("#entries")):
            self.assertTrue(area.evaluate("el => el.scrollWidth <= el.clientWidth"))
        page.get_by_role("button", name=department.name + "/", exact=True).press("Enter")
        expect(page.locator("#location")).to_have_value(str(department))
        expect(page.locator("#location")).to_be_focused()
        page.locator("#select").press("Enter")
        expect(directory).to_be_focused()
        state = department / "aimer-north-hospital"
        expect(page.locator("#directory")).to_have_value(str(state))
        page.locator("[name=portal]").fill("http://north-hospital.example")
        secret = secrets.token_urlsafe(32)
        token = page.locator("[name=token]")
        expect(token).to_have_attribute("type", "password")
        token.fill(secret)
        page.locator("#install").click()
        expect(page.get_by_role("alert")).to_contain_text("HTTPS")
        self.assertFalse(state.exists())
        page.locator("[name=portal]").fill("https://north-hospital.example")
        expect(page.locator("#preview")).to_contain_text("https://north-hospital.example")
        expect(page.locator("#impact")).to_contain_text("dossier de données")
        self.assertNotIn(secret, page.locator("#preview").inner_text())
        page.locator("#install").click()
        expect(page.locator("#result-title")).to_have_text("Installation vérifiée")
        conf = json.loads((state / "hospital.json").read_text())
        self.assertEqual(install_hospital.vault.credentials(state, conf)["worker-token"], secret)
        self.assertEqual(json.loads((state / "hospital.json").read_text())["mode"], "node")
        self.assertNotIn(secret, page.locator("body").inner_text())
        expect(token).to_have_value("")
        expect(page.locator("#medical-check")).to_be_hidden()
        expect(page.locator("#result-site")).to_contain_text(str(state))
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        self.assertFalse(self.errors)
