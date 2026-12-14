"""Complete all 32 practical labs offline from each localized landing page."""

import os
from itertools import product
from pathlib import Path
from unittest import TestCase

from playwright.sync_api import expect, sync_playwright

DOCS = Path(__file__).resolve().parents[1] / "docs"
LAB = (DOCS / "drift-lab.html").as_uri()
STANDALONE_LABS = (
    "planes",
    "tiles",
    "boxes",
    "agreement",
    "coverage",
    "federated",
    "quorum",
    "topic",
    "polarity",
    "geometry",
    "occlusion",
    "inventory",
    "subjects",
    "bootstrap",
    "protocol",
    "search",
    "stitch",
    "crop",
    "paired",
    "target",
    "balance",
    "fixed",
    "cell",
    "citation",
)
GUIDES = (
    ("labs-1-8.html", "drift-lab.md"),
    ("labs-9-16.html", "more-labs.md"),
    ("labs-17-24.html", "advanced-labs.md"),
    ("labs-25-32.html", "audit-labs.md"),
)
COMMANDS = {
    "swap": "drift_demo swap",
    "contrast": "drift_demo contrast",
    "false-alarm": "practicals nuclei",
    "replacement": "drift_demo replacement",
    "missing": "drift_demo missing",
    "weights": "drift_demo weights",
    "disjoint": "practicals masks",
    "stable": "practicals digits",
    **{name: f"practicals {name}" for name in STANDALONE_LABS},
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
        number = list(COMMANDS).index(name) + 1
        book = GUIDES[(number - 1) // 8][0]
        folder = "" if language == "en" else f"{language}/"
        expect(page.locator("#guide")).to_have_attribute("href", f"{folder}{book}#lab-{number}")

    def reveal_solution(self, solved):
        page = self.page
        expect(page.locator("#samples")).to_be_hidden()
        expect(page.locator("#metrics")).to_be_hidden()
        expect(page.locator("#report")).to_be_visible()
        expect(page.locator("#report")).not_to_be_empty()
        summary = page.locator("#solution summary")
        answer = page.locator("#solution p")
        expect(answer).to_be_hidden()
        summary.click()
        expect(answer).to_be_visible()
        expect(answer).not_to_be_empty()
        expect(page.locator("#cases .solved")).to_have_count(solved)
        expect(page.locator("#feedback")).to_be_empty()
        self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
        summary.click()

    def download_notebook(self):
        with self.page.expect_download() as downloaded:
            self.page.locator("#download").click()
        notebook = downloaded.value
        self.assertTrue(notebook.suggested_filename.endswith(".md"))
        return notebook.path().read_text(encoding="utf-8-sig")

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
            case "planes":
                page.locator("#plane").fill("1")
            case "tiles":
                page.locator("#overlap").fill("96")
            case "boxes":
                page.locator("#offset").fill("80")
            case "agreement":
                page.locator("#reader").select_option("30")
            case "coverage":
                page.locator("#restored").check()
                page.locator("#check").click()
                expect(page.locator("#feedback.retry")).not_to_be_empty()
                page.locator("#added").check()
            case "federated":
                page.locator("#absent").select_option("Biscoe")
                page.locator("#check").click()
                expect(page.locator("#feedback.retry")).not_to_be_empty()
                page.locator("#cap").check()
            case "quorum":
                page.locator("#tolerance").fill("1")
                page.locator("#quorum").select_option("2")
            case "topic":
                expect(page.locator("#microscopy")).to_be_checked()
                expect(page.locator("#nuclei")).to_be_checked()
                page.locator("#segmentation").check()
                page.locator("#internal").uncheck()
            case "polarity":
                page.locator("#mode").select_option("MONOCHROME1")
                page.locator("#offset").select_option("-255")
            case "geometry":
                page.locator("#spacing").select_option("1.24")
                page.locator("#origin").select_option("0")
            case "occlusion":
                page.locator("#fill").select_option("mean")
                page.locator("#cell").select_option("2")
            case "inventory":
                page.locator("#export").select_option("C")
            case "subjects":
                page.locator("#subject3").select_option("train")
                page.locator("#subject5").select_option("test")
            case "bootstrap":
                page.locator("#flowers").select_option("50")
            case "protocol":
                page.locator("#threshold").select_option("2")
                page.locator("#factor").select_option("1")
            case "search":
                page.locator("#terms").select_option("feathers aquatic predator")
            case "stitch":
                page.locator("#threshold").select_option("0.6")
            case "crop":
                page.locator("#dx").select_option("80")
                page.locator("#dy").select_option("60")
            case "paired":
                page.locator("#variant").select_option("B")
            case "target":
                page.locator("#task").select_option("classification")
                page.locator("#band").select_option("3")
            case "balance":
                page.locator("#restore").select_option("20")
            case "fixed":
                page.locator("#divisor").select_option("4")
            case "cell":
                page.locator("#row").select_option("2")
                page.locator("#column").select_option("3")
            case "citation":
                page.locator("#excerpt").select_option("C")
                page.locator("#claim").select_option("18")
        page.locator("#check").click()
        expect(page.locator("#feedback.success")).not_to_be_empty()

    def check_static_guide(self, page, language, source):
        expect(page.locator("html")).to_have_attribute("lang", language)
        expect(page.locator("script")).to_have_count(0)
        online_docs = "https://github.com/Smartappli/AIMER_2027/blob/main/docs/"
        expect(page.locator(f'a[href*=".md"]:not([href^="{online_docs}"])')).to_have_count(0)
        markdown = source.read_text(encoding="utf-8").splitlines()
        title = next(line[3:] for line in markdown if line.startswith("## "))
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
        start = 1 + 8 * [filename for _, filename in GUIDES].index(source.name)
        self.assertEqual(
            page.locator("section.lab").evaluate_all("labs => labs.map(lab => lab.id)"),
            [f"lab-{number}" for number in range(start, start + 8)],
        )
        if source.name == "drift-lab.md":
            url = "https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/drift_demo.py"
            page.locator(f'a[href="{url}"]').click(trial=True)
            command = "benchmarks.drift_demo swap"
        else:
            command = "benchmarks." + list(COMMANDS.values())[start - 1]
        if source.name == "audit-labs.md":
            expect(page.locator(".lab img")).to_have_count(3)
            page.wait_for_function(
                "() => [...document.querySelectorAll('.lab img')].every(i => i.alt && i.naturalWidth)"
            )
        expect(page.locator("pre code").first).to_contain_text(command)
        solutions = page.locator("details")
        expect(solutions).to_have_count(8)
        for solution in solutions.all():
            summary = solution.locator("summary")
            answer = solution.locator("p").first
            expect(summary).not_to_be_empty()
            expect(answer).to_be_hidden()
            summary.press("Enter")
            expect(answer).to_be_visible()
            expect(answer).not_to_be_empty()
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def static_page(self):
        page = self.page.context.browser.new_page(
            java_script_enabled=False, offline=True, viewport={"width": 320, "height": 720}
        )
        self.addCleanup(page.close)
        page.on("request", self.check_request)
        return page

    def test_guides_and_solutions_without_javascript(self):
        page = self.static_page()
        section = page.locator("noscript section:target")
        links = section.locator(":scope > a")
        for language in ("fr", "en", "nl", "de"):
            with self.subTest(language=language):
                page.goto(LAB)
                page.locator(f'#languages a[lang="{language}"]').press("Enter")
                expect(section).to_have_attribute("lang", language)
                expect(section).to_be_in_viewport()
                expect(section.locator("h2")).not_to_be_empty()
                expect(links).to_have_count(len(GUIDES))
                for index, (name, source) in enumerate(GUIDES):
                    path = name if language == "en" else f"{language}/{name}"
                    expect(links.nth(index)).to_have_attribute("href", path)
                    links.first.focus()
                    for _ in range(index):
                        page.keyboard.press("Tab")
                    expect(links.nth(index)).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page).to_have_url((DOCS / path).as_uri())
                    self.check_static_guide(page, language, (DOCS / path).with_name(source))
                    page.go_back()
                    expect(page).to_have_url(f"{LAB}#{language}/swap")
                    # Mobile browsers can reset the scroll position on history navigation.
                    page.evaluate("window.scrollTo(0, 0)")
                    expect(section).to_have_attribute("lang", language)
                    expect(section).to_be_in_viewport(ratio=1)
                    self.assertLess(section.bounding_box()["y"], page.viewport_size["height"] / 2)
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))

    def test_direct_lab_links_without_javascript(self):
        page = self.static_page()
        for language in ("fr", "en", "nl", "de"):
            folder = "" if language == "en" else f"{language}/"
            for number, name in enumerate(COMMANDS, 1):
                if name == "swap":  # The default menu is covered with all guides above.
                    continue
                with self.subTest(language=language, name=name):
                    page.goto(f"{LAB}#{language}/{name}")
                    current = page.locator("noscript section:visible")
                    expect(current).to_have_attribute("lang", language)
                    link = current.locator("a:target")
                    book = GUIDES[(number - 1) // 8][0]
                    expect(link).to_have_attribute("href", f"{folder}{book}#lab-{number}")
                    link.press("Enter")
                    expect(page.locator("section.lab:target")).to_have_id(f"lab-{number}")
                    page.go_back()
                    page.evaluate("window.scrollTo(0, 0)")
                    expect(link).to_be_in_viewport()

    def test_play_all_cases_from_each_landing_page(self):
        page = self.page
        # The README links to /en/ while the language switcher uses the site root.
        for directory in ("", "en", "fr", "nl", "de"):
            with self.subTest(directory=directory):
                language = directory or "en"
                page.goto((DOCS / directory / "index.html").as_uri())
                page.locator('.actions a[href*="drift-lab.html"]').click()
                expect(page.locator("#cases a")).to_have_count(len(COMMANDS))
                headings = []
                for number, name in enumerate(COMMANDS, start=1):
                    self.wait_for_exercise(language, name)
                    headings.append(f"## {number}. {page.locator('#question').inner_text()}")
                    expect(page.locator("#cases .solved")).to_have_count(number - 1)
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    if name in STANDALONE_LABS:
                        self.reveal_solution(number - 1)
                    self.complete(name)
                    expect(page.locator("#cases .solved")).to_have_count(number)
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    if number < len(COMMANDS):
                        page.locator("#next").press("Enter")
                content = self.download_notebook()
                self.assertEqual(
                    [line for line in content.splitlines() if line.startswith("## ")], headings
                )
                for command in COMMANDS.values():
                    self.assertIn(f"benchmarks.{command}", content)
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
        content = self.download_notebook()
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

    def test_new_examples_explain_the_boundaries_and_load_offline(self):
        page = self.page
        results = page.locator("#results dd")
        for name in STANDALONE_LABS:
            with self.subTest(name=name):
                page.goto(f"{LAB}#en/{name}")
                self.wait_for_exercise("en", name)
                page.locator("#check").click()
                expect(page.locator("#feedback.retry")).not_to_be_empty()
                if name == "topic":
                    expect(results.last).to_have_text("Blocked")
                elif name == "boxes":
                    page.locator("#offset").fill("70")
                    page.locator("#check").click()
                    expect(page.locator("#feedback.retry")).not_to_be_empty()
                elif name == "inventory":
                    page.locator("#export").select_option("B")
                    page.locator("#check").click()
                    expect(page.locator("#feedback.retry")).not_to_be_empty()
                elif name == "search":
                    page.locator("#terms").select_option("feathers aquatic")
                    expect(results).to_have_text(["Penguin", "0.839"])
                    page.locator("#check").click()
                    expect(page.locator("#feedback.retry")).not_to_be_empty()
                self.complete(name)
                if name in (
                    "polarity",
                    "geometry",
                    "occlusion",
                    "inventory",
                    "stitch",
                    "crop",
                    "paired",
                ):
                    images = page.locator("#report img")
                    expect(images).to_have_count(
                        {"polarity": 2, "inventory": 4, "crop": 2, "paired": 3}.get(name, 1)
                    )
                    page.wait_for_function(
                        "() => [...document.querySelectorAll('#report img')].every(i => i.naturalWidth > 0)"
                    )
                if name in ("planes", "tiles", "boxes", "agreement", "topic"):
                    expect(page.locator("#report img")).to_have_count(1)
                    page.wait_for_function(
                        "() => document.querySelector('#report img').naturalWidth > 0"
                    )
                match name:
                    case "planes":
                        expect(results).to_have_text(["34", "21,734"])
                    case "tiles":
                        expect(page.locator(".tile.covering")).to_have_count(1)
                    case "boxes":
                        expect(results).to_have_text(["0.5", "Yes", "No"])
                    case "agreement":
                        expect(page.locator(".disputed")).to_contain_text("10 · A")
                        expect(results).to_have_text(["1", "0.871", "0.9231", "0.9474"])
                    case "coverage":
                        expect(results).to_have_text(["7 / 7", "7 / 7"])
                    case "federated":
                        expect(results).to_have_text(["2", "50 %"])
                    case "quorum":
                        expect(results).to_have_text(["2", "Yes"])
                        page.locator("#quorum").select_option("3")
                        expect(results).to_have_text(["2", "No"])
                    case "topic":
                        expect(results.last).to_have_text("microscopy nuclei segmentation")
                    case "polarity":
                        expect(results).to_have_text(["38 … 129", "0"])
                    case "geometry":
                        expect(results).to_have_text(["Yes", "8,695"])
                    case "occlusion":
                        expect(results.first).to_have_text("-0.0062")
                    case "inventory":
                        expect(results.first).to_have_text("23,391")
                    case "subjects":
                        expect(results).to_have_text(["4 / 4", "0"])
                    case "bootstrap":
                        expect(results).to_have_text(["14.64", "0.94"])
                    case "protocol":
                        expect(results).to_have_text(["146 / 178", "Yes"])
                    case "search":
                        expect(results).to_have_text(["Penguin", "0.965"])
                    case "stitch":
                        expect(results).to_have_text(["3", "0.6786"])
                    case "crop":
                        expect(results).to_have_text(["Yes", "0"])
                    case "paired":
                        expect(results).to_have_text(["0.8064", "0"])
                    case "target":
                        expect(results).to_have_text(["6 / 6", "118"])
                    case "balance":
                        expect(results).to_have_text(["7.8431", "Yes"])
                    case "fixed":
                        expect(results).to_have_text(["31.5503", "0.2136"])
                    case "cell":
                        expect(results).to_have_text(["13", "Yes"])
                    case "citation":
                        expect(results.last).to_have_text("Unique record and number present")

    def test_each_advanced_lab_has_one_solution_in_every_language(self):
        page = self.page
        for language in ("fr", "en", "nl", "de"):
            for name in list(COMMANDS)[16:]:
                with self.subTest(language=language, name=name):
                    page.goto(f"{LAB}#{language}/{name}")
                    self.wait_for_exercise(language, name)
                    fields = page.locator("#controls select")
                    choices = fields.evaluate_all(
                        "fields => fields.map(f => Array.from(f.options, o => o.value))"
                    )
                    solutions = []
                    for settings in product(*choices):
                        for index, value in enumerate(settings):
                            fields.nth(index).select_option(value)
                        page.locator("#check").press("Enter")
                        self.assertTrue(
                            page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        )
                        if page.locator("#feedback.success").count():
                            solutions.append(settings)
                    self.assertEqual(len(solutions), 1, solutions)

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
