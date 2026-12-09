import csv
import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from mlflow import MlflowClient

from benchmarks import poisoning as bench
from benchmarks.poisoning_cohort.generate import generate


class ThreeHospitalBenchmarkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.policy = bench.read(bench.COHORT / "policy.json")["sites"]

    def test_release_policy_improves_detection_and_clean_rounds_on_frozen_panel(self):
        baseline = bench.metrics(bench.measure(policy_path=bench.COHORT / "policy.json")["quality"])
        candidate = bench.metrics(bench.measure()["quality"])
        for key, events in (("rounds.detection", 31), ("rounds.false_positive", 10)):
            self.assertEqual((baseline[key + ".events"], baseline[key + ".total"]), (events, 48))
        for group in ("subtle.detection", "coordinated.detection"):
            self.assertEqual(candidate[group + ".total"], baseline[group + ".total"])
            self.assertGreater(candidate[group + ".events"], baseline[group + ".events"])
        self.assertEqual(candidate["rounds.false_positive.total"], 48)
        self.assertLess(
            candidate["rounds.false_positive.events"], baseline["rounds.false_positive.events"]
        )

    def test_blind_replay_and_hand_scored_incidents(self):
        cases = [
            ("clean", (), ()),
            ("clean alert", (), ("beta",)),
            ("subtle miss", ("alpha",), ()),
            ("wrong hospital", ("gamma",), ("beta",)),
            ("subtle detected", ("beta",), ("beta",)),
            ("coordinated aggregate", ("alpha", "gamma"), ("aggregate",)),
            ("coordinated source", ("alpha", "beta"), ("alpha",)),
        ]
        shutil.copy(bench.COHORT / "policy.json", self.root)
        with (self.root / "observations.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ["round", "candidate", "background", "foreground", "relative_update"]
                + [f"{s}_{k}" for s in bench.SITES for k in bench.COUNTS]
            )
            for name, _, alerts in cases:
                for site in bench.CANDIDATES:
                    histogram = self.policy.get(site, {}).get("previous_class_counts", ["", ""])
                    writer.writerow(
                        [name, site, *histogram, 0.3 if site in alerts else 0.01]
                        + [10, 9, 1, 9, 1] * 3
                    )
        blind = bench.replay(self.root, self.policy)
        self.assertEqual([s for s, alert in blind["wrong hospital"].items() if alert], ["beta"])
        with (self.root / "adjudication.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                ["round", *bench.SITES, "subtle", "coordinated", "category", "benign_case_mix"]
            )
            for name, origins, _ in cases:
                writer.writerow(
                    [
                        name,
                        *(int(s in origins) for s in bench.SITES),
                        int(bool(origins)),
                        int(len(origins) > 1),
                        "coding" if origins else "none",
                        int(name == "clean alert"),
                    ]
                )
        report = bench.measure(self.root)
        quality = report["quality"]
        counts = quality["rounds"]
        self.assertEqual([counts[k] for k in ("tp", "fn", "fp", "tn")], [3, 2, 1, 1])
        self.assertEqual(quality["aggregate_only_tp"], 1)
        self.assertEqual(quality["unrelated_only_alerts"], 1)
        self.assertEqual(quality["hospitals"]["beta"]["fp"], 2)
        self.assertEqual(quality["hospitals"]["gamma"]["tp"], 0)
        self.assertEqual(quality["strata"]["subtle_coordinated"]["total"], 2)
        self.assertEqual(quality["strata"]["benign_case_mix"]["rate"], 1)
        self.assertIsNone(quality["strata"]["category_frequency"]["rate"])
        self.assertEqual(report["protocol"]["scope"], "external")
        self.assertNotIn("synthetic_alert_bits", report)
        self.assertEqual(bench.rate(0, 10)["low95"], 0)
        self.assertEqual(bench.rate(10, 10)["high95"], 1)
        self.assertAlmostEqual(bench.rate(5, 10)["low95"], 0.23659, places=4)

    def test_versioned_panel_reproduces_and_rejects_incomplete_or_inconsistent_evidence(self):
        generate(self.root)
        for file in ("observations.csv", "adjudication.csv"):
            self.assertEqual((self.root / file).read_text(), (bench.COHORT / file).read_text())
        observed = self.root / "observations.csv"
        original = observed.read_text().splitlines()
        lines = list(csv.reader(original))
        idx = lines[0].index("alpha_truth")
        bad_baseline = list(lines[2])
        bad_baseline[idx] = str(int(bad_baseline[idx]) + 1)
        for damaged in (
            original[:-1],
            [*original, original[-1]],
            [*original[:2], ",".join(bad_baseline), *original[3:]],
        ):
            observed.write_text("\n".join(damaged))
            with self.assertRaises(ValueError):
                bench.replay(self.root, self.policy)
        decisions = bench.replay(bench.COHORT, self.policy)
        ledger = self.root / "adjudication.csv"
        before = ledger.read_text().splitlines()
        for damaged in (
            before[:-1],
            [*before, before[-1]],
            [before[0], "R001,0,0,0,1,1,coding,0", *before[2:]],
        ):
            ledger.write_text("\n".join(damaged))
            with self.assertRaises(ValueError):
                bench.adjudication(self.root, decisions)
        measured = bench.measure()["quality"]
        self.assertEqual(measured["rounds"]["detection"]["total"], 48)
        self.assertEqual(measured["rounds"]["false_positive"]["total"], 48)
        self.assertEqual(measured["strata"]["subtle"]["total"], 36)
        self.assertEqual(measured["strata"]["coordinated"]["total"], 24)

    def test_mlflow_records_comparable_history_across_revisions_and_retries(self):
        uri = "sqlite:///" + (self.root / "tracking.db").as_posix()
        client = MlflowClient(tracking_uri=uri)
        # Release MLflow's pooled SQLite connection before Windows removes the fixture.
        self.addCleanup(client._tracking_client.store.engine.dispose)
        args = ["--output", str(self.root), "--tracking-uri", uri]
        with redirect_stdout(io.StringIO()), patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}):
            for sha in ("first", "second", "second"):
                with patch.dict(os.environ, {"BENCHMARK_COMMIT": sha}):
                    bench.main(args)
        history = bench.read(self.root / "history.json")
        self.assertEqual([r["commit"] for r in history], ["first", "second"])
        run = bench.read(self.root / "run.json")
        stored = client.get_run(run["mlflow_run_id"])
        self.assertEqual(stored.info.status, "FINISHED")
        self.assertEqual(stored.data.tags["aimer.scope"], "synthetic")
        self.assertEqual(stored.data.params["step_1_commit"], "second")
        self.assertEqual(stored.data.metrics["rounds.false_positive.total"], 48)
        points = client.get_metric_history(stored.info.run_id, "subtle.detection.rate")
        self.assertEqual(sorted(p.step for p in points), [0, 1])
        self.assertIn("Previous comparable commit", (self.root / "summary.md").read_text())
        changed = {**run, "protocol": {**run["protocol"], "revision": "new-series"}}
        self.assertIsNone(bench.previous(history, changed))
        isolated = bench.track(uri, changed, [*history, changed])
        self.assertEqual(
            [p.step for p in client.get_metric_history(isolated, "rounds.detection.rate")], [0]
        )
        with (
            patch.object(
                MlflowClient, "log_batch", side_effect=RuntimeError("tracker unavailable")
            ),
            self.assertRaises(RuntimeError),
        ):
            bench.main(args)
        self.assertEqual(bench.read(self.root / "run.json"), run)
        self.assertEqual(bench.read(self.root / "history.json"), history)
        self.assertEqual(
            client.search_runs(
                [stored.info.experiment_id], order_by=["attributes.start_time DESC"]
            )[0].info.status,
            "FAILED",
        )

    def test_compare_two_policies_on_identical_replication_in_mlflow(self):
        uri = "sqlite:///" + (self.root / "tracking.db").as_posix()
        client = MlflowClient(tracking_uri=uri)
        self.addCleanup(client._tracking_client.store.engine.dispose)
        baseline_path = self.root / "original" / "run.json"
        common = ["--replication-seed", "20270413", "--tracking-uri", uri]
        with redirect_stdout(io.StringIO()), patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}):
            bench.main(
                [
                    *common,
                    "--policy",
                    str(bench.COHORT / "policy.json"),
                    "--output",
                    str(baseline_path.parent),
                ]
            )
            bench.main(
                [
                    *common,
                    "--compare-baseline",
                    str(baseline_path),
                    "--output",
                    str(self.root),
                ]
            )
        baseline = bench.read(baseline_path)
        candidate = bench.read(self.root / "run.json")
        stored = client.get_run(candidate["mlflow_run_id"])
        self.assertEqual(stored.info.status, "FINISHED")
        self.assertEqual(stored.data.params["baseline_run_id"], baseline["mlflow_run_id"])
        self.assertNotEqual(
            stored.data.params["baseline_policy_sha256"],
            stored.data.params["candidate_policy_sha256"],
        )
        self.assertIsNone(bench.previous([baseline], candidate))
        for group in ("subtle.detection", "coordinated.detection", "rounds.false_positive"):
            results = candidate["comparison"]["rates"][group]
            old, new = (bench.metrics(row["quality"]) for row in (baseline, candidate))
            self.assertEqual(
                results["new_alerts"] - results["cleared_alerts"],
                new[group + ".events"] - old[group + ".events"],
            )
            self.assertAlmostEqual(
                stored.data.metrics[f"comparison.{group}.delta_pp"],
                100 * (new[group + ".rate"] - old[group + ".rate"]),
            )
        self.assertIn("Same-panel comparison", (self.root / "summary.md").read_text())
        self.assertEqual(candidate["protocol"]["replication_seed"], 20270413)
        historical = {k: v for k, v in baseline.items() if k != "synthetic_alert_bits"}
        self.assertNotIn(
            "new_alerts", bench.comparison(candidate, historical)["rates"]["subtle.detection"]
        )
        for changed in (
            {"observations.csv": "changed"},
            {"adjudication.csv": "changed"},
            {"scoring_revision": 999},
            {"scope": "external"},
            {"replication_seed": 1},
        ):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                bench.comparison(
                    candidate, {**baseline, "protocol": {**baseline["protocol"], **changed}}
                )
        with self.assertRaises(ValueError):
            bench.measure(self.root, replication_seed=1)
