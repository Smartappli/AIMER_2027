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
                self.assertEqual(
                    run.data.metrics["updated_vs_original.rounds.detection.eligible_panels"], 2
                )
            finally:
                client._tracking_client.store.engine.dispose()
        self.assertIn("19 through 20", study.summary(report))

    def test_paired_global_deltas_with_different_and_empty_denominators(self):
        # (eligible rounds, baseline events, candidate events) in four neutral panels.
        detection = [(10, 5, 4), (0, 0, 0), (100, 50, 50), (20, 10, 12)]
        false_alerts = [(0, 0, 0), (5, 1, 2), (0, 0, 0), (0, 0, 0)]

        def measure(*, policy_path, replication_seed):
            eligible, before, after = detection[replication_seed]
            clean, old_alerts, new_alerts = false_alerts[replication_seed]
            tp, fp = (before, old_alerts) if policy_path == "old" else (after, new_alerts)
            return {
                "protocol": {
                    "revision": policy_path,
                    "policy.json": policy_path,
                    "observations.csv": str(replication_seed),
                    "adjudication.csv": str(replication_seed),
                    "replication_seed": replication_seed,
                    "scoring_revision": 2,
                    "scope": "synthetic",
                },
                "commit": "test",
                "versions": {},
                "quality": {
                    "aggregate_only_tp": 0,
                    "unrelated_only_alerts": 0,
                    "hospitals": {},
                    "strata": {},
                    "rounds": {
                        "detection": study.poisoning.rate(tp, eligible),
                        "false_positive": study.poisoning.rate(fp, clean),
                        "tp": tp,
                        "fn": eligible - tp,
                        "fp": fp,
                        "tn": clean - fp,
                    },
                },
            }

        policies = {"old": "old", "new": "new"}
        with patch.object(study.poisoning, "measure", side_effect=measure):
            report = study.evaluate(0, 4, policies)
            fewer = study.evaluate(1, 1, policies)
        pair = report["paired"]["new_vs_old"]
        counts = pair["rounds.detection"]
        self.assertEqual(
            [
                counts[k]
                for k in (
                    "eligible_panels",
                    "lower_rate_panels",
                    "equal_rate_panels",
                    "higher_rate_panels",
                )
            ],
            [3, 1, 1, 1],
        )
        deltas = report["panel_deltas_pp"]["new_vs_old"]["rounds.detection"]
        self.assertEqual(set(deltas), {"0", "2", "3"})
        for key, expected in (("0", -10), ("2", 0), ("3", 10)):
            self.assertAlmostEqual(deltas[key], expected)
        self.assertAlmostEqual(counts["min_panel_delta_pp"], -10)
        self.assertEqual(counts["median_panel_delta_pp"], 0)
        self.assertAlmostEqual(counts["max_panel_delta_pp"], 10)
        self.assertAlmostEqual(counts["delta_pp"], 100 / 130)
        self.assertEqual(pair["rounds.false_positive"]["eligible_panels"], 1)
        self.assertAlmostEqual(pair["rounds.false_positive"]["median_panel_delta_pp"], 20)
        empty = fewer["paired"]["new_vs_old"]["rounds.detection"]
        self.assertEqual(empty["eligible_panels"], 0)
        self.assertNotIn("median_panel_delta_pp", empty)
        self.assertIn("Incident detection | 0 | 0 | 0 | 0 | n/a", study.summary(fewer))
        self.assertIn("3 | 1 | 1 | 1 | -10.00 | +0.00 | +10.00 | +0.77", study.summary(report))
        legacy = {**report, "paired": {"new_vs_old": {"rounds.detection": {"delta_pp": 0}}}}
        self.assertNotIn("Paired changes across panels", study.summary(legacy))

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
