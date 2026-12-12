import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tools.archive_cohort import build_cohort
from tools.archive_migration import run_study
from tools.archive_study_summary import aggregate


class ArchiveStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.corpus = Path(temp.name) / "corpus"
        build_cohort(cls.corpus, replicates=1)

    def test_paired_recovery_and_resource_counts(self):
        report = run_study(self.corpus)
        summary, samples = aggregate([report])
        self.assertEqual(len(samples[0]), 6 * (1 + 4 * 5))
        self.assertEqual(summary["inventory"]["counts_per_run"]["decapsulate"], 6)
        results = summary["strategies"]
        scenarios = ("baseline", "revoke_v1", "revoke_v2", "revoke_v1_v2")
        for strategy, expected in {
            "retain": (6, 3, 3, 0),
            "selective": (6, 6, 3, 3),
            "budgeted": (6, 5, 5, 4),
            "full": (6, 6, 6, 6),
        }.items():
            with self.subTest(strategy=strategy):
                counts = results[strategy]["recovery"]
                self.assertEqual(tuple(counts[s]["exact"] for s in scenarios), expected)
        written = {
            name: result["migration"]["counts_per_run"]["bytes_written"]
            for name, result in results.items()
        }
        self.assertEqual(written["retain"], 0)
        self.assertEqual(written["selective"], report["budget_bytes"])
        self.assertLess(written["budgeted"], report["budget_bytes"])
        self.assertEqual(written["full"], 2 * report["budget_bytes"])
        self.assertEqual(
            summary["single_revocation_frontier"][-1],
            {"guaranteed_objects": 6, "minimum_bytes": written["full"]},
        )
        double_loss = results["budgeted"]["recovery"]["revoke_v1_v2"]
        self.assertEqual(double_loss["plaintext_bytes_restored"], 2 * (4096 + 65536))
        self.assertEqual(double_loss["plaintext_bytes_total"], 2 * (4096 + 65536 + 2097169))
        inconsistent = deepcopy(report)
        inconsistent["rows"][0]["recovery"]["baseline"]["outcome"] = "revoked"
        with self.assertRaises(ValueError):
            aggregate([report, inconsistent])

    def test_exact_budget_preserves_each_named_record_across_both_withdrawals(self):
        manifest = json.loads((self.corpus / "manifest.json").read_bytes())
        largest_size = max(row["size"] for row in manifest["records"])
        largest = [row for row in manifest["records"] if row["size"] == largest_size]
        required = {row["key"] for row in largest}
        cost = sum((self.corpus / row["file"]).stat().st_size for row in largest)
        report = run_study(self.corpus, cost, required_ids=iter(required))
        summary, _ = aggregate([report])
        self.assertEqual(summary["required_ids"], sorted(required))
        self.assertEqual(summary["required_rewrite_bytes"], cost)
        self.assertEqual(
            summary["single_revocation_frontier"][0],
            {"guaranteed_objects": 4, "minimum_bytes": cost},
        )
        self.assertEqual(
            summary["strategies"]["budgeted"]["migration"]["counts_per_run"]["bytes_written"],
            cost,
        )
        budgeted = [row for row in report["rows"] if row["strategy"] == "budgeted"]
        restored = [
            {row["key"] for row in budgeted if row["recovery"][phase]["outcome"] == "exact"}
            for phase in ("revoke_v1", "revoke_v2")
        ]
        self.assertEqual([len(keys) for keys in restored], [4, 4])
        self.assertEqual(restored[0] & restored[1], required)

        with patch("tools.archive_migration.migrate") as migrate:
            with self.assertRaisesRegex(ValueError, "exceeding"):
                run_study(self.corpus, cost - 1, required_ids=required)
            migrate.assert_not_called()
        with self.assertRaisesRegex(ValueError, "Incompatible required"):
            aggregate([report, {**report, "required_ids": []}])

        # Preserve the totals while exchanging a required recovery for another record.
        original = next(row for row in budgeted if row["key"] in required)
        substitute = next(
            row for row in budgeted if row["recovery"]["revoke_v1"]["outcome"] == "revoked"
        )
        original["recovery"]["revoke_v1"]["outcome"] = "revoked"
        substitute["recovery"]["revoke_v1"]["outcome"] = "exact"
        with self.assertRaisesRegex(ValueError, "Required object.*not restored"):
            aggregate([report])

    def test_inventory_must_match_the_authenticated_key_version(self):
        path = self.corpus / "manifest.json"
        original = path.read_bytes()
        self.addCleanup(path.write_bytes, original)
        manifest = json.loads(original)
        manifest["records"][0]["version"] = "v2"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected envelope key version"):
            run_study(self.corpus)
