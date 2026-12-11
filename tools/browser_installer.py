"""Use the real local installer in Chrome, substituting only the long-running Docker operation."""

import json
import os
import secrets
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
        expect(page.locator("#preview")).to_contain_text("owner@example.test")
        expect(page.locator("#action-effect")).to_contain_text("secrets")
        page.locator("#prepare").click()
        expect(page.locator("#result-title")).to_have_text("Configuration prête")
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
        page.get_by_role("radio", name="Nœud de calcul", exact=True).check()
        page.get_by_role("button", name="Continuer").click()
        expect(page.locator("[name=admin_email]")).to_be_hidden()
        page.locator("[name=site]").fill("north-hospital")
        department = self.root / ("radiologyresearch" * 4)
        department.mkdir()
        page.locator("#directory").fill(str(department))
        page.locator("[data-field=directory]").click()
        expect(page.get_by_role("dialog")).to_be_visible()
        page.locator("#select").click()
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
