import json
import os
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.archive_cohort import build_cohort
from tools.archive_migration import run_study
from tools.archive_priority_comparison import compare


class ArchivePriorityComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        corpus = Path(temp.name) / "corpus"
        manifest = json.loads(build_cohort(corpus, replicates=1).read_text(encoding="utf-8"))
        cls.required = {
            r["version"]: r["key"]
            for r in manifest["records"]
            if (r["version"], r["size"]) in (("v1", 2097169), ("v2", 65536))
        }
        cls.unconstrained = run_study(corpus)
        cls.named = run_study(corpus, required_ids=cls.required.values())

    def test_paired_results_include_record_identity_and_actual_costs(self):
        report = compare(self.unconstrained, self.named)
        inventory = {row["key"]: row["bytes_read"] for row in self.named["inventory"]}
        required = sorted(self.required.values())
        cost = sum(inventory[key] for key in required)
        original_cost = sum(
            row["bytes_read"] for row in self.named["inventory"] if row["size"] < 2097169
        )
        self.assertEqual(report["required_rewrite_bytes"], cost)
        self.assertEqual(report["required_ids"], required)
        self.assertEqual(report["objects"], 6)
        self.assertEqual(report["additional_bytes_written"], cost - original_cost)
        self.assertEqual(
            report["policies"]["unconstrained"],
            {
                "bytes_written": original_cost,
                "exact": {"revoke_v1": 5, "revoke_v2": 5},
                "common_objects": 4,
                "required_ids_restored_in_both": [self.required["v2"]],
            },
        )
        self.assertEqual(
            report["policies"]["named"],
            {
                "bytes_written": cost,
                "exact": {"revoke_v1": 4, "revoke_v2": 4},
                "common_objects": 2,
                "required_ids_restored_in_both": required,
            },
        )
        shuffled = deepcopy(self.named)
        shuffled["rows"].reverse()
        self.assertEqual(compare(self.unconstrained, shuffled), report)

    def test_rejects_nonpaired_corpus_budget_environment_and_ids(self):
        for field, value in (
            ("manifest_sha256", "0" * 64),
            ("budget_bytes", self.named["budget_bytes"] + 1),
            ("environment", {}),
            ("writer", {}),
            ("required_ids", []),
            ("required_ids", ["missing"]),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(self.unconstrained, {**self.named, field: value})
        with self.assertRaisesRegex(ValueError, "first report must be unconstrained"):
            compare(self.named, self.unconstrained)
        inconsistent = deepcopy(self.named)
        for row in inconsistent["rows"]:
            if row["key"] == self.required["v1"]:
                row["initial_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "inventories differ"):
            compare(self.unconstrained, inconsistent)

    def test_rejects_wrong_named_outcome_and_compensating_cost_errors(self):
        altered = deepcopy(self.named)
        required_rows = [
            row
            for row in altered["rows"]
            if row["strategy"] == "budgeted" and row["key"] in self.required.values()
        ]
        required_rows[0]["recovery"]["revoke_v1"]["outcome"] = "revoked"
        with self.assertRaisesRegex(ValueError, "disagrees with final version"):
            compare(self.unconstrained, altered)
        required_rows[0]["recovery"]["revoke_v1"]["outcome"] = "exact"
        required_rows[0]["migration"]["bytes_written"] += 1
        required_rows[1]["migration"]["bytes_written"] -= 1
        with self.assertRaisesRegex(ValueError, "measured rewrite cost disagree"):
            compare(self.unconstrained, altered)

    def test_rejects_measurements_exchanged_between_equal_size_records(self):
        with TemporaryDirectory() as directory:
            corpus = Path(directory) / "corpus"
            manifest = json.loads(build_cohort(corpus, replicates=2).read_text(encoding="utf-8"))
            twins = sorted(
                (r for r in manifest["records"] if r["version"] == "v1" and r["size"] == 4096),
                key=lambda r: r["key"],
            )
            # This budget buys exactly one of the two cheapest records in each generation.
            budget = 2 * (corpus / twins[0]["file"]).stat().st_size
            required = [twins[0]["key"]]
            unconstrained = run_study(corpus, budget)
            named = run_study(corpus, budget, required_ids=required)
        comparison = compare(unconstrained, named)
        self.assertEqual(
            comparison["policies"]["unconstrained"]["required_ids_restored_in_both"], required
        )
        budgeted = {r["key"]: r for r in unconstrained["rows"] if r["strategy"] == "budgeted"}
        first, second = [budgeted[twin["key"]] for twin in twins]
        self.assertEqual((first["final_version"], second["final_version"]), ("v3", "v1"))
        for field in ("migration", "recovery"):
            first[field], second[field] = second[field], first[field]
        with self.assertRaisesRegex(ValueError, "measured rewrite cost disagree"):
            compare(unconstrained, named)

    def test_rejects_unexpected_final_key_generation(self):
        altered = deepcopy(self.named)
        row = next(r for r in altered["rows"] if r["strategy"] == "budgeted")
        for final in ("v2" if row["version"] == "v1" else "v1", "unregistered"):
            with (
                self.subTest(final=final),
                self.assertRaisesRegex(ValueError, "Unexpected rotation"),
            ):
                row["final_version"] = final
                compare(self.unconstrained, altered)
