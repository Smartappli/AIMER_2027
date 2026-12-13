"""Complete the eight practical labs offline from each localized landing page."""

import os
from pathlib import Path
from unittest import TestCase

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = (DOCS / "drift-lab.html").as_uri()
COMMANDS = {
    "swap": "drift_demo swap",
    "contrast": "drift_demo contrast",
    "false-alarm": "practicals nuclei",
    "replacement": "drift_demo replacement",
    "missing": "drift_demo missing",
    "weights": "drift_demo weights",
    "disjoint": "practicals masks",
    "stable": "practicals digits",
}


class DriftLabBrowserTests(TestCase):
    def setUp(self):
        playwright = self.enterContext(sync_playwright())
        browser = playwright.chromium.launch(
            channel=os.getenv("WORKSHOP_BROWSER_CHANNEL", "chrome") or None
        )
        self.addCleanup(browser.close)
        self.page = browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        self.page.set_default_timeout(10000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("request", self.check_request)

    def check_request(self, request):
        if request.url.startswith(("http:", "https:")):
            self.errors.append(request.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def wait_for_exercise(self, language, name):
        page = self.page
        fragment = f"#{language}/{name}"
        expect(page).to_have_url(LAB + fragment)
        expect(page.locator("html")).to_have_attribute("lang", language)
        expect(page.locator("#cases a[aria-current=step]")).to_have_attribute("href", fragment)
        expect(page.locator("#question")).not_to_be_empty()
        expect(page.locator("#command")).to_contain_text(COMMANDS[name])

    def complete(self, name):
        page = self.page
        match name:
            case "swap":
                page.locator("#scope").select_option("A")
                page.locator("#limit").press("End")
                page.locator("#check").press("Enter")
                expect(page.locator("#feedback.retry")).not_to_be_empty()
                expect(page.locator("#cases .solved")).to_have_count(0)
                page.locator("#limit").press("Home")
                expect(page.locator("#limit")).to_have_value("0")
            case "contrast":
                page.locator("#low").fill("10")
                page.locator("#high").fill("110")
            case "false-alarm":
                page.locator("#threshold").select_option("0.4")
                page.locator("#remove").check()
            case "replacement":
                expect(page.locator("#samples")).to_be_hidden()
                page.locator("#before").select_option("old")
                page.locator("#after").select_option("new")
            case "missing":
                page.locator("#clean").fill("3")
                page.locator("#alarms").fill("1")
            case "weights":
                page.locator("#p10").select_option("1")
                page.locator("#p30").select_option("1")
                page.locator("#p80").select_option("2")
            case "disjoint":
                page.locator("#shift").fill("2")
            case "stable":
                page.locator("#candidate").select_option("mirror")
                page.locator("#candidate").select_option("fresh")
        page.locator("#check").click()
        expect(page.locator("#feedback.success")).not_to_be_empty()

    def test_play_all_cases_from_each_landing_page(self):
        page = self.page
        # The README links to /en/ while the language switcher uses the site root.
        for directory in ("", "en", "fr", "nl", "de"):
            with self.subTest(directory=directory):
                language = directory or "en"
                page.goto((DOCS / directory / "index.html").as_uri())
                page.locator('.actions a[href*="drift-lab.html"]').click()
                expect(page.locator("#cases a")).to_have_count(len(COMMANDS))
                for number, name in enumerate(COMMANDS, start=1):
                    self.wait_for_exercise(language, name)
                    expect(page.locator("#cases .solved")).to_have_count(number - 1)
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    self.complete(name)
                    expect(page.locator("#cases .solved")).to_have_count(number)
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    if number < len(COMMANDS):
                        page.locator("#next").press("Enter")
                page.locator("#restart").click()
                self.wait_for_exercise(language, "swap")
                expect(page.locator("#cases .solved")).to_have_count(0)
                expect(page.locator("#download")).to_be_disabled()

    def test_missing_values_and_offline_images(self):
        page = self.page
        page.goto(f"{LAB}#fr/missing")
        self.wait_for_exercise("fr", "missing")
        page.locator("#metrics").click()
        expect(page.locator("#report td").filter(has_text="0 → —").first).to_be_visible()
        page.locator("#samples").click()
        expect(page.locator("#report .pictures")).to_be_visible()
        expect(page.locator("#report .pictures canvas")).to_have_count(9)
        self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
        page.goto(f"{LAB}#de/replacement")
        self.wait_for_exercise("de", "replacement")
        page.locator("#metrics").click()
        expect(page.locator("#report .unpaired")).to_have_count(2)
        expect(page.locator("#samples")).to_be_hidden()

    def test_language_switch_preserves_work_until_reload(self):
        page = self.page
        page.goto(f"{LAB}#fr/missing")
        self.wait_for_exercise("fr", "missing")
        expect(page.locator("#download")).to_be_disabled()
        self.complete("missing")
        page.locator('#languages [lang="nl"]').click()
        self.wait_for_exercise("nl", "missing")
        expect(page.locator("#clean")).to_have_value("3")
        expect(page.locator("#alarms")).to_have_value("1")
        expect(page.locator("#cases .solved")).to_have_count(1)
        with page.expect_download() as downloaded:
            page.locator("#download").click()
        notebook = downloaded.value
        self.assertTrue(notebook.suggested_filename.endswith(".md"))
        content = notebook.path().read_text(encoding="utf-8-sig")
        self.assertIn("benchmarks.drift_demo missing", content)
        self.assertIn("25 %", content)
        self.assertNotIn("benchmarks.drift_demo swap", content)
        page.locator("#alarms").fill("0")
        expect(page.locator("#download")).to_be_disabled()
        page.locator("#reset").click()
        expect(page.locator("#clean")).to_have_value("0")
        self.complete("missing")
        page.reload()
        self.wait_for_exercise("nl", "missing")
        expect(page.locator("#cases .solved")).to_have_count(0)
        expect(page.locator("#download")).to_be_disabled()

    def test_public_examples_require_the_intended_actions(self):
        page = self.page
        page.goto(f"{LAB}#en/false-alarm")
        self.wait_for_exercise("en", "false-alarm")
        expect(page.locator("#results dd")).to_have_text(["12", "11", "1", "1"])
        expect(page.locator(".field .prediction")).to_have_count(12)
        page.locator("#check").click()
        expect(page.locator("#feedback.retry")).not_to_be_empty()
        self.complete("false-alarm")
        expect(page.locator("#results dd")).to_have_text(["12", "12", "0", "0"])
        page.goto(f"{LAB}#en/disjoint")
        self.wait_for_exercise("en", "disjoint")
        page.locator("#shift").fill("3")
        page.locator("#check").click()
        expect(page.locator("#feedback.retry")).not_to_be_empty()
        self.complete("disjoint")
        expect(page.locator("#results dd")).to_have_text(["0.9962", "0.365"])
        page.wait_for_function(
            "() => document.images.length === 6 && [...document.images].every(i => i.naturalWidth)"
        )
        page.goto(f"{LAB}#en/stable")
        self.wait_for_exercise("en", "stable")
        page.locator("#candidate").select_option("fresh")
        page.locator("#check").click()
        expect(page.locator("#feedback.retry")).not_to_be_empty()
        self.complete("stable")

    def test_prediction_moves_to_the_opposite_half(self):
        page = self.page
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(f"{LAB}#en/disjoint")
        self.wait_for_exercise("en", "disjoint")
        page.locator("#samples").click()
        masks = page.locator(".pictures tbody tr").last.locator("canvas")
        expect(masks).to_have_count(3)
        self.assertEqual(
            masks.evaluate_all(
                """canvases => canvases.map(canvas => [1, 17].map(x =>
                    canvas.getContext("2d").getImageData(x, 0, 1, 1).data[0]))"""
            ),
            [[80, 40], [255, 18], [18, 255]],
        )
