"""Play the static drift exercises from a checkout, without a web server."""

import os
from pathlib import Path
from unittest import TestCase

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = (DOCS / "drift-lab.html").as_uri()
ANSWERS = {
    "swap": 0,
    "contrast": 2,
    "false-alarm": 1,
    "replacement": 2,
    "missing": 0,
    "weights": 2,
    "disjoint": 1,
    "stable": 0,
}


class DriftLabBrowserTests(TestCase):
    def setUp(self):
        playwright = self.enterContext(sync_playwright())
        browser = playwright.chromium.launch(
            channel=os.getenv("WORKSHOP_BROWSER_CHANNEL", "chrome") or None
        )
        self.addCleanup(browser.close)
        self.page = browser.new_page(offline=True, viewport={"width": 320, "height": 720})
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.on("request", self.check_request)

    def check_request(self, request):
        if request.url.startswith(("http:", "https:")):
            self.errors.append(request.url)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def test_play_all_cases_from_each_landing_page(self):
        page = self.page
        for language in ("en", "fr", "nl", "de"):
            folder = DOCS if language == "en" else DOCS / language
            page.goto((folder / "index.html").as_uri())
            page.locator('.actions a[href*="drift-lab.html"]').click()
            expect(page.locator("html")).to_have_attribute("lang", language)
            expect(page.locator("#cases a")).to_have_count(len(ANSWERS))
            for number, (name, correct) in enumerate(ANSWERS.items(), start=1):
                with self.subTest(language=language, name=name):
                    expect(page).to_have_url(f"{LAB}#{language}/{name}")
                    expect(page.locator("#command")).to_contain_text(f"drift_demo {name}")
                    expect(page.locator("#question")).not_to_be_empty()
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    choices = page.locator("#answers button")
                    expect(choices).to_have_count(3)
                    choices.nth((correct + 1) % 3).press("Enter")
                    expect(page.locator("#feedback.retry p")).not_to_be_empty()
                    choices.nth(correct).press("Space")
                    expect(page.locator("#feedback.success p")).not_to_be_empty()
                    expect(page.locator("#cases .solved")).to_have_count(number)
                    if number < len(ANSWERS):
                        page.locator("#next").press("Enter")
            page.locator("#restart").click()
            expect(page.locator("#cases .solved")).to_have_count(0)
            expect(page.locator("#feedback")).to_be_empty()

    def test_missing_values_images_and_language_switch(self):
        page = self.page
        page.goto(f"{LAB}#fr/missing")
        expect(page.locator("#report tbody tr").nth(4).locator("td").first).to_contain_text("0 → —")
        page.locator("#answers button").first.click()
        page.locator("#samples").click()
        expect(page.locator("canvas")).to_have_count(9)
        page.locator('#languages [lang="nl"]').click()
        expect(page).to_have_url(f"{LAB}#nl/missing")
        expect(page.locator("#feedback.success strong")).to_have_text("Juist")
        expect(page.locator("#samples")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#score")).to_contain_text("1 / 8")
        page.reload()
        expect(page.locator("#score")).to_contain_text("0 / 8")
        page.goto(f"{LAB}#de/replacement")
        expect(page.locator(".unpaired")).to_have_count(2)
        expect(page.locator("#samples")).to_be_hidden()

    def test_prediction_moves_to_the_opposite_half(self):
        page = self.page
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(f"{LAB}#en/disjoint")
        page.locator("#samples").click()
        masks = page.locator(".pictures tbody tr").last.locator("canvas")
        self.assertEqual(
            masks.evaluate_all(
                """canvases => canvases.map(canvas => [1, 17].map(x =>
                    canvas.getContext("2d").getImageData(x, 0, 1, 1).data[0]))"""
            ),
            [[80, 40], [255, 18], [18, 255]],
        )
