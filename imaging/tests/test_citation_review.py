import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from pathlib import Path

from benchmarks import citation_review as review
from workshop_ml.synthesis_format import resolve


def example():
    passages = [{"quote": "The example used two images.", "title": "Private source"}]
    generated = resolve(
        {
            "statements": [
                {
                    "text": "The example used two images.",
                    "sources": [{"id": 0, "support": passages[0]["quote"][:-1]}],
                }
            ]
        },
        passages,
    )
    return [
        {"id": "q1", **generated},
        {
            "id": "q2",
            "status": "generated",
            "statements": [
                {"text": "The comparison was fair.", "citations": []},
                {
                    "text": "The two images came from one site.",
                    "citations": [
                        {"quote": "There were two images."},
                        {"quote": "One site enrolled."},
                    ],
                },
            ],
        },
        {"id": "q3", "status": "no_evidence", "statements": []},
        {"id": "q4", "status": "unavailable", "statements": []},
        {"id": "q5", "status": "extractive", "statements": generated["statements"]},
    ]


class CitationReviewTests(unittest.TestCase):
    def setUp(self):
        self.answers = example()
        self.a = review.template(self.answers)
        self.b = deepcopy(self.a)

    def test_denominators_disagreements_and_uncited_statements(self):
        for sheet in (self.a, self.b):
            row = sheet["cases"]["q1"][0]
            row["supported"] = True
            row["citations"][0]["contributes"] = True
        row = self.a["cases"]["q2"][1]
        row["supported"] = True
        row["citations"][0]["contributes"] = True
        row["citations"][1]["contributes"] = True
        other = self.b["cases"]["q2"][1]
        other["supported"] = False
        other["citations"][0]["contributes"] = False
        report = review.compare(self.answers, self.a, self.b)
        self.assertEqual(report["questions"], 5)
        self.assertEqual(
            report["responses"],
            dict(generated=2, extractive=1, warming=0, no_evidence=1, unavailable=1),
        )
        generated = report["by_status"]["generated"]
        self.assertEqual((generated["statements"], generated["uncited"]), (3, 1))
        support = generated["support_of_cited_statements"]
        self.assertEqual((support["both_rated"], support["disagreements"]), (2, 1))
        self.assertEqual(support["reader_a"]["coverage_including_uncited"], 2 / 3)
        self.assertEqual(support["reader_b"]["coverage_including_uncited"], 1 / 3)
        contributions = generated["contribution_of_citations"]
        self.assertEqual(
            (contributions["total"], contributions["both_rated"], contributions["disagreements"]),
            (3, 2, 1),
        )
        self.assertEqual(
            contributions["reader_b"], dict(yes=1, no=1, missing=1, fraction_among_rated=0.5)
        )
        self.assertIsNone(
            report["by_status"]["extractive"]["support_of_cited_statements"]["reader_a"][
                "coverage_including_uncited"
            ]
        )
        for sensitive in ("Private source", "images", "sha256", "q1", self.a["sha256"]):
            self.assertNotIn(sensitive, json.dumps(report))

    def test_missing_ratings_are_distinct_from_absent_citations(self):
        self.b["cases"]["q1"][0]["supported"] = True
        report = review.compare(self.answers, self.a, self.b)
        support = report["by_status"]["generated"]["support_of_cited_statements"]
        self.assertEqual((support["both_rated"], support["disagreements"]), (0, 0))
        self.assertIsNone(support["reader_a"]["fraction_among_rated"])
        self.assertEqual(support["reader_a"]["coverage_denominator"], 1)
        self.assertEqual(support["reader_a"]["missing"], 2)
        self.assertEqual(support["reader_b"]["coverage_denominator"], 2)
        self.assertEqual(support["reader_b"]["coverage_including_uncited"], 0.5)

    def test_different_modes_are_never_combined(self):
        self.answers[4]["status"] = "warming"
        a = review.template(self.answers)
        b = deepcopy(a)
        a["cases"]["q5"][0]["supported"] = False
        b["cases"]["q5"][0]["supported"] = True
        modes = review.compare(self.answers, a, b)["by_status"]
        self.assertEqual(modes["warming"]["support_of_cited_statements"]["disagreements"], 1)
        self.assertEqual(modes["generated"]["support_of_cited_statements"]["disagreements"], 0)
        self.assertEqual(modes["extractive"]["statements"], 0)

    def test_abstention_only_preserves_questions_without_ratings(self):
        data = self.answers[2:4]
        form = review.template(data)
        report = review.compare(data, form, deepcopy(form))
        self.assertEqual(report["questions"], 2)
        for group in report["by_status"].values():
            self.assertEqual(group["statements"], 0)
            self.assertIsNone(
                group["contribution_of_citations"]["reader_a"]["fraction_among_rated"]
            )

    def test_refuse_changed_evidence_bad_votes_missing_and_extra_rows(self):
        for edit in (
            lambda s: s.update(sha256="wrong"),
            lambda s: s["cases"].pop("q4"),
            lambda s: s["cases"]["q1"].clear(),
            lambda s: s["cases"]["q1"][0].update(text="Another claim"),
            lambda s: s["cases"]["q1"][0].update(supported=1),
            lambda s: s["cases"]["q1"][0].update(extra=True),
            lambda s: s["cases"]["q2"][0].update(supported=True),
            lambda s: s["cases"]["q2"][1]["citations"].reverse(),
            lambda s: s["cases"]["q2"][1]["citations"][0].update(contributes="yes"),
        ):
            changed = deepcopy(self.b)
            edit(changed)
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                review.compare(self.answers, self.a, changed)
        self.answers[0]["statements"][0]["citations"][0]["title"] = "Different edition"
        with self.assertRaises(ValueError):
            review.compare(self.answers, self.a, self.b)

    def test_refuse_bad_inputs(self):
        for data in (
            [],
            {},
            [None],
            [self.answers[0]] * 2,
            [{"id": " ", "status": "unavailable", "statements": []}],
            [self.answers[2] | {"status": "generated"}],
            [self.answers[0] | {"status": "no_evidence"}],
            [self.answers[0] | {"status": "unknown"}],
            [self.answers[0] | {"statements": [{"text": "", "citations": []}]}],
            [self.answers[0] | {"statements": [{"text": "A", "citations": [{}]}]}],
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                review.template(data)

    def test_local_cli_round_trip_and_separate_files(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source, a, b = [root / name for name in ("source.json", "a.json", "b.json")]
        source.write_text(json.dumps(self.answers))
        out = io.StringIO()
        with redirect_stdout(out):
            review.main([str(source)])
        self.assertNotIn("Private source", out.getvalue())
        self.assertNotIn("generated", out.getvalue())
        a.write_text(out.getvalue())
        b.write_text(out.getvalue())
        report = io.StringIO()
        with redirect_stdout(report):
            review.main([str(source), "--reviews", str(a), str(b)])
        self.assertEqual(
            json.loads(report.getvalue()), review.compare(self.answers, self.a, self.b)
        )
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            review.main([str(source), "--reviews", str(a), str(a)])
        b.write_text('{"cases": {}, "cases": {}}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            review.load(b)
