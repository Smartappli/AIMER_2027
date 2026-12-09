import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mlflow import MlflowClient

from benchmarks import poisoning_replications as study


class ReplicationComparisonTests(unittest.TestCase):
    def test_paired_runs_share_panels_and_log_weighted_counts(self):
        policies = {"original": study.POLICIES["v1"], "updated": study.POLICIES["v2"]}
        report = study.evaluate(19, 2, policies)
        self.assertEqual([p["seed"] for p in report["panels"]], [19, 20])
        self.assertNotEqual(
            report["panels"][0]["observations_sha256"], report["panels"][1]["observations_sha256"]
        )
        for group, denom in (
            ("rounds.detection", 96),
            ("rounds.false_positive", 96),
            ("subtle.detection", 72),
            ("coordinated.detection", 48),
            ("subtle_coordinated.detection", 24),
            ("alpha.detection", 52),
        ):
            old, new = (report["pooled"][name][group] for name in policies)
            changes = report["paired"]["updated_vs_original"][group]
            self.assertEqual(new["total"], denom)
            self.assertEqual(new["total"], old["total"])
            self.assertAlmostEqual(
                changes["delta_pp"], 100 * (new["events"] - old["events"]) / denom
            )
            if group != "alpha.detection":
                self.assertEqual(
                    changes["new_alerts"] - changes["cleared_alerts"], new["events"] - old["events"]
                )
        with tempfile.TemporaryDirectory() as tmp:
            uri = "sqlite:///" + (Path(tmp) / "mlflow.db").as_posix()
            client = MlflowClient(tracking_uri=uri)
            try:
                run = client.get_run(study.track(report, uri))
                self.assertEqual(run.info.status, "FINISHED")
                self.assertEqual(
                    run.data.params["original.sha256"], report["profiles"]["original"]["sha256"]
                )
                self.assertEqual(run.data.metrics["updated.rounds.detection.total"], 96)
                self.assertAlmostEqual(
                    run.data.metrics["updated_vs_original.subtle.detection.delta_pp"],
                    report["paired"]["updated_vs_original"]["subtle.detection"]["delta_pp"],
                )
            finally:
                client._tracking_client.store.engine.dispose()
        self.assertIn("19 through 20", study.summary(report))

    def test_weights_by_denominator_and_rejects_empty_seed_range(self):
        aggregated = {}
        with patch.object(study.poisoning, "metrics", side_effect=lambda values: values):
            for eligible, events in [(2, 1), (10, 2)]:
                study.accumulate_rates(
                    aggregated, {"quality": {"subtle.total": eligible, "subtle.events": events}}
                )
        self.assertEqual(aggregated["subtle"], {"total": 12, "events": 3})
        for seed, count in [(-1, 1), (0, 0)]:
            with self.assertRaises(ValueError):
                study.evaluate(seed, count, study.POLICIES)
