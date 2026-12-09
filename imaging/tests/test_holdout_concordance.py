"""Verify the independently enrolled holdout votes used for release."""

import unittest

from workshop_ml import validation
from workshop_ml.review_evidence import record_corroboration, release_decision, valid_warnings


class ConcordanceTests(unittest.TestCase):
    def test_selected_profile_can_only_use_enrolled_rules_for_the_model_task(self):
        limits = {"dice": 0.1, "mae": 2, "recall": 0.2}
        v2 = {"mae": 1, "recall": 0.1}
        v3 = {
            "mae": {"two_sites": 1, "three_sites": 0.5},
            "recall": {"two_sites": 0.1, "three_sites": 0.05},
        }
        config = {"poisoning_profiles": {"v2": v2, "v3": v3}}
        for selected, valid in (("v2", v2), ("v3", v3)):
            self.assertEqual(
                validation.study_corroboration(config, selected, "count", limits), valid
            )
            self.assertEqual(
                validation.study_corroboration({"corroboration": valid}, selected, "count", limits),
                valid,
            )
        for selection, rule in (
            ("v2", {"recall": 0.1}),
            ("v3", v2),
            ("v2", v3),
            ("other", v2),
            ("v3", {"mae": v3["mae"], "recall": {"three_sites": 0.1, "two_sites": 0.05}}),
        ):
            with (
                self.subTest(selection=selection, rule=rule),
                self.assertRaises(validation.ReviewFailure),
            ):
                validation.study_corroboration({"corroboration": rule}, selection, "count", limits)

    def test_thresholds_and_quorums_on_three_hospitals(self):
        baseline = {"device": {"dice": 1.0}}
        policy = {"dice": {"two_sites": 0.125, "three_sites": 0.0625}}
        for losses, decision in (
            ((0.125, 0.125, 0.0625), "approved"),
            ((0.125, 0.125, 0.125), "quarantine"),
            ((0.25, 0.25, 0), "quarantine"),
            ((0.25, 0.0625, 0), "approved"),
            ((0.50, 0, 0), "quarantine"),
        ):
            with self.subTest(losses=losses):
                reports = {}
                for site, loss in zip(("alpha", "beta", "gamma"), losses, strict=True):
                    report = {"metrics": {}, "reasons": []}
                    validation.compare_holdout(
                        report, baseline, {"device": {"dice": 1.0 - loss}}, {"dice": 0.25}, policy
                    )
                    self.assertTrue(valid_warnings(report["holdout_warnings"], ("dice",)))
                    reports[site] = report
                self.assertEqual(release_decision(reports), decision)
                record_corroboration(reports)
                self.assertEqual(
                    any(r["reasons"] for r in reports.values()), decision == "quarantine"
                )
                if losses == (0.125, 0.125, 0.125):
                    self.assertEqual(reports["alpha"]["reasons"], ["corroborated.three_sites.dice"])

    def test_invalid_quorum_configuration_fails_closed(self):
        for rule in (
            {"two_sites": 0.125},
            {"two_sites": 0.0625, "three_sites": 0.125},
            {"two_sites": 0.25, "three_sites": 0.125},
            {"two_sites": 0.125, "three_sites": float("nan")},
        ):
            with self.subTest(rule=rule), self.assertRaises(validation.ReviewFailure):
                validation.warning_thresholds({"dice": rule}, {"dice": 0.25})
        self.assertFalse(valid_warnings(["three_sites.recall"], ("dice",)))
        self.assertFalse(valid_warnings(["three_sites.three_sites.dice"], ("dice",)))
