import json
import tempfile
import unittest
from pathlib import Path

from workshop_ml import study_cards


class StudyCardTests(unittest.TestCase):
    def setUp(self):
        papers = json.loads(study_cards.SOURCES.read_text(encoding="utf-8"))
        self.paper = next(paper for paper in papers if paper["id"] == "1807.10165")
        self.study = next(
            study
            for study in self.paper["studies"]
            if study["id"] == "asu-mayo-polyps" and study["model"][1] == "unetplusplus"
        )
        self.paper["studies"] = [self.study]

    def read_card(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "study-cards.json"
            path.write_text(json.dumps([self.paper]), encoding="utf-8")
            models = [(*self.study["model"], "", "", {})]
            return next(iter(study_cards.read_cards({}, models, path).values()))

    def test_metric_must_match_the_whole_number_in_both_texts(self):
        cell = self.study["metric_cells"][0]
        self.assertEqual(self.read_card()["fields"]["metrics"]["cells"][0]["value"], "32.12")
        self.study["metric_cells"] = [cell]
        cell["value"] = "32"
        for quote, claim in (("32.12", "32.12%"), ("32.12", "32."), ("32.", "32.12%")):
            with (
                self.subTest(quote=quote, claim=claim),
                self.assertRaisesRegex(ValueError, "Invalid reviewed metric cell"),
            ):
                self.paper["passages"][cell["anchor"]][2] = quote
                self.study["fields"]["metrics"][0] = claim
                self.read_card()
        self.paper["passages"][cell["anchor"]][2] = "The score was 32."
        self.study["fields"]["metrics"][0] = "The score was 32."
        self.assertEqual(self.read_card()["fields"]["metrics"]["cells"][0]["value"], "32")

    def test_pdf_digest_is_required_even_without_reported_metrics(self):
        self.study["fields"]["metrics"] = None
        del self.study["metric_cells"]
        card = self.read_card()
        self.assertEqual(card["fields"]["metrics"], {"status": "not_documented"})
        self.assertEqual(card["pdf_sha256"], self.paper["pdf_sha256"])
        for digest in ("oops", "x" * 64, None):
            with self.subTest(digest=digest), self.assertRaisesRegex(ValueError, "PDF SHA-256"):
                self.paper["pdf_sha256"] = digest
                self.read_card()
        del self.paper["pdf_sha256"]
        with self.assertRaisesRegex(ValueError, "PDF SHA-256"):
            self.read_card()
