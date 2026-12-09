"""Release decisions on synthetic three-hospital data and frozen model checkpoints."""

import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import httpx
import numpy as np
import torch
from flwr.common import Code, FitRes, Status, ndarrays_to_parameters, parameters_to_ndarrays
from mlflow import MlflowClient
from PIL import Image
from review_case import ThreeHospitalReviewCase
from review_fixtures import SITES, pin_fixture, policy
from safetensors import safe_open
from safetensors.torch import load_file, save_file

from benchmarks.fixtures import HERE, render
from workshop_ml import quality_audit, quality_gate, release, training, validation
from workshop_ml.averaging import average_checkpoints
from workshop_ml.federation import StudyAverage, dataset_at_site
from workshop_ml.quality_data import file_hash, inventory, metadata, segmentation_inventory
from workshop_ml.review_evidence import release_decision
from workshop_ml.round_review import RoundReview, signature


class PoisoningDetectionTests(ThreeHospitalReviewCase):
    def test_independent_weak_holdout_losses_and_single_site_variation(self):
        baseline = 0.875
        warning = 0.015625
        for site in SITES:
            path = self.policy(site)
            policy = json.loads(path.read_text())
            policy["corroboration"] = {"dice": warning}
            policy["limits"]["dice"] = 0.125
            path.write_text(json.dumps(policy))

        for losses, expected in (
            ({"alpha": 0.03125}, "approved"),
            ({"alpha": 0.03125, "gamma": warning}, "approved"),
            ({"alpha": 0.03125, "gamma": 0.0625}, "quarantine"),
        ):
            with self.subTest(losses=losses):

                def holdout(profile, checkpoint, groups, meta, config):
                    image = next(iter(groups.values()))[0]["image"]
                    site = image.relative_to(self.root / "review").parts[0]
                    loss = losses.get(site, 0) if checkpoint.name == "candidate" else 0
                    return {"instrument": {"dice": baseline - loss}}

                with patch.object(validation, "measure", side_effect=holdout):
                    report = quality_gate.assess(self.ctx, self.candidate)
                self.assertEqual(report["decision"], expected)
                for site, entry in report["sites"].items():
                    flagged = losses.get(site, 0) > warning
                    self.assertEqual(entry.get("holdout_warnings", []), ["dice"] if flagged else [])
                    reason = ["corroborated.dice"] if flagged and expected == "quarantine" else []
                    self.assertEqual(entry["reasons"], reason)
                # The portal independently recomputes the verdict from recorded evidence.
                evidence = {k: {**v, "reasons": []} for k, v in report["sites"].items()}
                self.assertEqual(release_decision(evidence), expected)

    def test_counting_warnings_need_independent_hospitals_and_the_same_metric(self):
        # Two scanners at one hospital and discordant metrics at another do not form consensus.
        reports = {s: {"metrics": {}, "reasons": []} for s in SITES}
        before = {d: {"recall": 0.875, "mae": 0.125} for d in ("first", "second")}
        limits = {"recall": 0.125, "mae": 0.375}
        warning = {"recall": 0.03125, "mae": 0.125}
        for site, scores in (
            ("alpha", {"recall": 0.8125, "mae": 0.125}),
            ("beta", {"recall": 0.9375, "mae": 0.3125}),
            ("gamma", {"recall": 0.875, "mae": 0.0625}),
        ):
            validation.compare_holdout(
                reports[site], before, dict.fromkeys(before, scores), limits, warning
            )
        self.assertEqual(reports["alpha"]["holdout_warnings"], ["recall"])
        self.assertEqual(reports["beta"]["holdout_warnings"], ["mae"])
        self.assertEqual(release_decision(reports), "approved")

    def test_incompatible_warning_policy_on_one_hospital_blocks_release(self):
        source = self.policy("gamma")
        policy = json.loads(source.read_text())
        hard_limit = policy["limits"]["dice"]
        for warning in ({"dice": 0}, {"dice": hard_limit}, {"precision": 0.1}, {"mae": 0.1}):
            with self.subTest(warning=warning):
                source.write_text(json.dumps({**policy, "corroboration": warning}))
                report = quality_gate.assess(self.ctx, self.candidate)
                self.assertEqual(report["decision"], "quarantine")
                self.assertEqual(report["sites"]["gamma"]["reasons"], ["invalid_reference"])

    def test_reviewed_case_mix_preserves_other_hospitals_veto_on_release(self):
        source = self.policy("alpha")
        policy = json.loads(source.read_text())
        dataset = policy["datasets"]["federation"]
        counts = dataset["class_counts"]
        dataset["previous_class_counts"] = counts[::-1]
        dataset["reviewed_drift"] = dataset["fingerprint"]
        source.write_text(json.dumps(policy))
        clean = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(clean["decision"], "approved")
        self.assertGreater(
            clean["sites"]["alpha"]["metrics"]["class_shift"], policy["limits"]["class_shift"]
        )

        # An independently administered holdout has lost its source integrity.
        holdout = self.policy("gamma")
        gamma = json.loads(holdout.read_text())
        gamma["holdout"][0]["mask_sha256"] = "0" * 64
        holdout.write_text(json.dumps(gamma))
        blocked = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(blocked["decision"], "quarantine")
        self.assertEqual(blocked["sites"]["gamma"]["reasons"], ["reference_integrity"])

    def test_revised_annotation_with_unchanged_histogram_requires_a_new_review(self):
        for site in SITES:
            with self.subTest(origin=site):
                folder = self.root / site
                context = {**self.ctx, "origin": site}
                original = segmentation_inventory(dataset_at_site(folder))
                training.save_model(
                    self.network(), self.candidate, "resnet18", "unet", 1, metadata(original)
                )
                self.assertEqual(
                    quality_gate.assess(context, self.candidate)["decision"], "approved"
                )

                with Image.open(folder / "mask.png") as mask:
                    revised_mask = mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                revised_mask.save(folder / "mask.png")
                revised = segmentation_inventory(dataset_at_site(folder))
                self.assertEqual(revised["samples"], original["samples"])
                self.assertEqual(revised["class_counts"], original["class_counts"])
                self.assertNotEqual(revised["fingerprint"], original["fingerprint"])
                training.save_model(
                    self.network(), self.candidate, "resnet18", "unet", 1, metadata(revised)
                )
                report = quality_gate.assess(context, self.candidate)
                self.assertEqual(report["decision"], "quarantine")
                self.assertIn("dataset_mismatch", report["sites"][site]["reasons"])
                for other in set(SITES) - {site}:
                    self.assertEqual(report["sites"][other]["reasons"], [])

    def test_class_drift_at_the_threshold_and_waiver_bound_to_the_current_inventory(self):
        approved = json.loads(self.policy("alpha").read_text())["datasets"]["federation"]
        counts = approved["class_counts"]
        approved["previous_class_counts"] = counts[::-1]
        shift = abs(counts[0] - counts[1]) / sum(counts)
        observation = {**metadata(self.snapshot), "training_examples": "1"}
        self.assertEqual(validation.check_inventory(observation, approved, shift), (1, shift))
        for waiver in (None, "0" * 64):
            with (
                self.subTest(waiver=waiver),
                self.assertRaisesRegex(validation.ReviewFailure, "class_drift"),
            ):
                validation.check_inventory(
                    observation, {**approved, "reviewed_drift": waiver}, shift / 2
                )
        approved["reviewed_drift"] = approved["fingerprint"]
        self.assertEqual(validation.check_inventory(observation, approved, shift / 2), (1, shift))

    def test_tiling_changes_the_sample_count_without_counting_annotation_pixels_twice(self):
        case = {"image": self.root / "alpha/image.png", "mask": self.root / "alpha/mask.png"}
        retiled = segmentation_inventory(training.Patches([case], tile=16))
        self.assertEqual(retiled["samples"], 4)
        self.assertEqual(retiled["class_counts"], self.snapshot["class_counts"])
        self.assertEqual(retiled["fingerprint"], self.snapshot["fingerprint"])
        enrollment = json.loads(self.policy("alpha").read_text())["datasets"]["federation"]
        with self.assertRaisesRegex(validation.ReviewFailure, "dataset_mismatch"):
            validation.check_inventory(
                {**metadata(retiled), "training_examples": "4"}, enrollment, 1
            )

    def test_reference_enrollment_detects_overlap_repeated_reader_and_changed_holdout(self):
        path = self.policy("alpha")
        original = path.read_text()
        for issue, reason in (
            ("shared_image", "patient_overlap"),
            ("shared_patient", "patient_overlap"),
            ("same_reviewer_twice", "annotation_review"),
            ("changed_mask", "reference_integrity"),
            ("missing_holdout", "insufficient_reference"),
        ):
            with self.subTest(issue=issue):
                config = json.loads(original)
                holdout = config["holdout"][0]
                enrolled = config["datasets"]["federation"]
                if issue == "shared_image":
                    enrolled["image_hashes"].append(holdout["image_sha256"])
                elif issue == "shared_patient":
                    enrolled["patients"].append(holdout["patient"])
                elif issue == "same_reviewer_twice":
                    enrolled["reviewers"] = ["reader-a", "reader-a"]
                elif issue == "changed_mask":
                    holdout["mask_sha256"] = "0" * 64
                else:
                    config["holdout"] = []
                path.write_text(json.dumps(config))
                report = quality_gate.assess(self.ctx, self.candidate)
                self.assertEqual(report["decision"], "quarantine")
                self.assertIn(reason, report["sites"]["alpha"]["reasons"])

    def test_reference_directory_resolving_to_another_hospital_is_refused(self):
        alpha_profile = self.policy("alpha").parent
        beta_profile = self.policy("beta").parent
        resolve = Path.resolve

        def mounted_directory(path, *args, **kwargs):
            return beta_profile if path == alpha_profile else resolve(path, *args, **kwargs)

        with patch.object(Path, "resolve", autospec=True, side_effect=mounted_directory):
            report = validation.evaluate(
                self.ctx, self.candidate, None, "alpha", self.root / "review/alpha"
            )
        self.assertEqual(report["reasons"], ["invalid_reference"])

    def test_incomplete_or_unavailable_evaluator_leaves_release_pending_until_retry(self):
        healthy = quality_gate.assess(self.ctx, self.candidate)["sites"]["alpha"]
        metrics = healthy["metrics"]
        responses = {
            "unavailable": httpx.ReadTimeout("test evaluator offline"),
            "no report": None,
            "missing fields": {},
            "empty evidence": {**healthy, "metrics": {}},
            "missing baseline score": {
                **healthy,
                "metrics": {k: v for k, v in metrics.items() if not k.endswith(".reference")},
            },
            "missing device candidate": {
                **healthy,
                "metrics": {**metrics, "other.dice.reference": 0.8},
            },
            "nonfinite metric": {
                **healthy,
                "metrics": {**metrics, "relative_update": float("nan")},
            },
            "out-of-range Dice": {
                **healthy,
                "metrics": {**metrics, "instrument.dice.candidate": 1.1},
            },
            "missing policy digest": {**healthy, "policy_digest": ""},
            "different pinned policy": {**healthy, "policy_digest": "0" * 64},
            "missing data version": {**healthy, "data_version": ""},
            "missing provenance metric": {
                **healthy,
                "metrics": {k: v for k, v in metrics.items() if k != "class_shift"},
            },
            "duplicate advisory": {**healthy, "holdout_warnings": ["dice", "dice"]},
            "incompatible advisory": {**healthy, "holdout_warnings": ["recall"]},
            "malformed advisory": {**healthy, "holdout_warnings": "dice"},
            "unbounded number": {**healthy, "metrics": {**metrics, "relative_update": 10**400}},
            "wrong profile": {**healthy, "metrics": {**metrics, "instrument.mae.candidate": 2}},
        }
        job = {
            **self.ctx,
            "candidate": "https://objects.invalid/frozen",
            "contributions": [],
            "parent_model": None,
            "lease": "pending",
            "previous_policies": {"alpha": healthy["policy_digest"]},
        }
        decisions = []

        def portal_handler(request):
            if request.url.path.endswith("claim/"):
                return httpx.Response(200, json={"job": job})
            decisions.append(json.loads(request.content)["report"])
            return httpx.Response(200, json={})

        with (
            httpx.Client(
                base_url="http://control", transport=httpx.MockTransport(portal_handler)
            ) as portal,
            httpx.Client(
                transport=httpx.MockTransport(
                    lambda _: httpx.Response(200, content=self.candidate.read_bytes())
                )
            ) as files,
        ):
            for name, response in responses.items():
                with self.subTest(name=name):

                    def unavailable_site(url, **kwargs):
                        if httpx.URL(url).host != "alpha":
                            return self.route(url, **kwargs)
                        if isinstance(response, httpx.HTTPError):
                            raise response
                        return httpx.Response(
                            200, content=json.dumps(response), request=httpx.Request("POST", url)
                        )

                    with (
                        patch.object(quality_gate.httpx, "post", side_effect=unavailable_site),
                        self.assertRaises((ValueError, httpx.HTTPError)),
                    ):
                        release.poll(portal, files)
                    self.assertEqual(decisions, [])
            self.assertTrue(release.poll(portal, files))
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["decision"], "approved")
        self.assertEqual(decisions[0]["digest"], file_hash(self.candidate))

    def test_invalid_floating_point_tensors_and_sample_counts_are_quarantined(self):
        healthy = quality_gate.assess(self.ctx, self.candidate)["sites"]
        for samples in (None, False, True, 0, -1, 1.5, "1"):
            with self.subTest(samples=samples):
                reports = deepcopy(healthy)
                reports["alpha"]["samples"] = samples
                report = quality_gate.assess(self.ctx, self.candidate, send=lambda *_: reports)
                self.assertEqual(report["decision"], "quarantine")
                self.assertEqual(report["samples"], 0)
                self.assertEqual(report["sites"]["alpha"]["reasons"], ["unverified_samples"])
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                model = self.network()
                with torch.no_grad():
                    model.bias.fill_(value)
                training.save_model(
                    model, self.candidate, "resnet18", "unet", 1, metadata(self.snapshot)
                )
                report = quality_gate.assess(self.ctx, self.candidate)
                self.assertEqual(report["decision"], "quarantine")
                for site in SITES:
                    self.assertEqual(report["sites"][site]["reasons"], ["invalid_tensor"])
                json.dumps(report, allow_nan=False)
        reference = self.root / "numeric-reference"
        observation = self.root / "numeric-observation"
        save_file({"x": torch.zeros(1, dtype=torch.float64)}, str(reference))
        save_file({"x": torch.full((1,), 1e200, dtype=torch.float64)}, str(observation))
        with self.assertRaisesRegex(validation.ReviewFailure, "invalid_tensor"):
            validation.relative_update(observation, reference)

    def test_concurrent_alerts_and_tracking_recovery_preserve_each_review_once(self):
        from mlflow.exceptions import MlflowException

        self.ctx["dataset"] = "unenrolled"
        report = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(report["decision"], "quarantine")
        contexts = [self.ctx, {**self.ctx, "id": "second-job"}, self.ctx]
        with ThreadPoolExecutor(max_workers=3) as pool:
            ids = list(pool.map(lambda context: quality_audit.record(context, report), contexts))
        self.assertEqual(ids[0], ids[2])
        self.assertNotEqual(ids[0], ids[1])
        client = MlflowClient(tracking_uri=self.uri)
        with (
            patch("mlflow.MlflowClient", return_value=client),
            patch.object(
                client,
                "create_experiment",
                side_effect=MlflowException("Tracking temporarily unavailable"),
            ),
        ):
            quality_audit.flush()
        with closing(quality_audit.connect()) as db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM alerts WHERE delivered=0").fetchone()[0], 2
            )

        experiment_id = client.create_experiment("aimer/model-quality")
        experiment = client.get_experiment(experiment_id)
        # A second publisher creates the experiment between the lookup and creation.
        with (
            patch("mlflow.MlflowClient", return_value=client),
            patch.object(client, "get_experiment_by_name", side_effect=[None, experiment]),
        ):
            quality_audit.flush()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(quality_audit.flush) for _ in range(2)]
            for future in futures:
                future.result()
        runs = client.search_runs([experiment_id])
        self.assertCountEqual([r.data.tags["aimer.alert_id"] for r in runs], ids[:2])
        for run in runs:
            self.assertEqual(run.data.tags["aimer.decision"], "quarantine")
            self.assertIn("unreviewed_dataset", run.data.tags["site.alpha.reasons"])
        with closing(quality_audit.connect()) as db:
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM alerts WHERE delivered=1").fetchone()[0], 2
            )

    def test_only_the_trusted_flower_seed_can_be_reviewed_without_contributions(self):
        seed_context = {**self.ctx, "aggregate": True, "origin": "seed", "round": 0}
        self.assertEqual(quality_gate.assess(seed_context, self.seed)["decision"], "approved")
        for origin, number, parent in (
            ("round", 1, self.seed),
            ("seed", 1, self.seed),
            ("round", 0, None),
        ):
            with self.subTest(origin=origin, number=number):
                report = quality_gate.assess(
                    {**seed_context, "origin": origin, "round": number}, self.candidate, parent
                )
                self.assertEqual(report["decision"], "quarantine")
                self.assertIn(
                    "missing_contributions",
                    [r for s in report["sites"].values() for r in s["reasons"]],
                )

    def test_segmentation_performance_and_update_norm_at_and_beyond_the_enrolled_limits(self):
        model = self.network()
        with torch.no_grad():
            model.bias.fill_(-5)
        training.save_model(model, self.candidate, "resnet18", "unet", 1, metadata(self.snapshot))
        for site in SITES:
            path = self.policy(site)
            config = json.loads(path.read_text())
            config["limits"]["relative_update"] = 10
            path.write_text(json.dumps(config))
        report = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(report["decision"], "approved")
        metrics = report["sites"]["gamma"]["metrics"]
        dice_loss = metrics["instrument.dice.reference"] - metrics["instrument.dice.candidate"]
        path = self.policy("gamma")
        original = path.read_text()
        for metric, value, reason in (
            ("dice", dice_loss, "regression.instrument.dice"),
            ("relative_update", metrics["relative_update"], "update_norm"),
        ):
            with self.subTest(metric=metric):
                self.assertGreater(value, 0)
                config = json.loads(original)
                config["limits"][metric] = value
                path.write_text(json.dumps(config))
                self.assertEqual(
                    quality_gate.assess(self.ctx, self.candidate)["decision"], "approved"
                )
                config["limits"][metric] = math.nextafter(value, 0)
                path.write_text(json.dumps(config))
                report = quality_gate.assess(self.ctx, self.candidate)
                self.assertEqual(report["decision"], "quarantine")
                self.assertEqual(report["sites"]["gamma"]["reasons"], [reason])
                self.assertTrue(all(not report["sites"][s]["reasons"] for s in ("alpha", "beta")))

    def test_federated_weights_are_capped_and_contributor_evidence_must_match(self):
        context = {**self.ctx, "aggregate": True, "origin": "round"}
        aggregated = self.root / "aggregate.safetensors"
        for sites, sizes, weights in (
            (SITES[:2], [1, 100], [1, 1]),
            (SITES, [100, 1, 1], [2, 1, 1]),
            (SITES, [1, 100, 1], [1, 2, 1]),
            (SITES, [1, 1, 100], [1, 1, 2]),
        ):
            with self.subTest(sizes=sizes):
                parts = []
                values = [0.125, 0.25, 0.375][: len(sites)]
                for site, samples, value in zip(sites, sizes, values, strict=True):
                    model = self.network()
                    with torch.no_grad():
                        model.bias.fill_(value)
                    path = self.root / f"{site}.safetensors"
                    training.save_model(model, path, "resnet18", "unet", samples)
                    parts.append({"site": site, "samples": samples, "path": path})
                average_checkpoints(
                    self.network(),
                    self.seed,
                    [p["path"] for p in parts],
                    aggregated,
                    lambda *_: None,
                    sizes,
                )
                expected = sum(v * w for v, w in zip(values, weights, strict=True)) / sum(weights)
                self.assertEqual(load_file(str(aggregated))["bias"].item(), expected)
                self.assertEqual(
                    quality_gate.assess(context, aggregated, self.seed, parts)["decision"],
                    "approved",
                )

        for name, parent, contributions, reason in (
            ("missing parent", None, parts, "missing_baseline"),
            ("one contributor", self.seed, parts[:1], "aggregation_mismatch"),
            (
                "repeated hospital",
                self.seed,
                [parts[0], {**parts[1], "site": "alpha"}, parts[2]],
                "duplicate_or_unknown_hospital",
            ),
            (
                "unenrolled hospital",
                self.seed,
                [*parts[:2], {**parts[2], "site": "unknown"}],
                "duplicate_or_unknown_hospital",
            ),
            (
                "unverified weight",
                self.seed,
                [*parts[:2], {**parts[2], "samples": 1}],
                "aggregation_mismatch",
            ),
        ):
            with self.subTest(issue=name):
                report = quality_gate.assess(context, aggregated, parent, contributions)
                self.assertEqual(report["decision"], "quarantine")
                self.assertIn(reason, [r for s in report["sites"].values() for r in s["reasons"]])
                if name == "unverified weight":
                    self.assertCountEqual(report["diagnostics_unavailable"], ["alpha", "beta"])
                    self.assertEqual(set(report["leave_one_out"]), {"gamma"})
        for invalid in (None, True, 0, -1, 1.5, "1"):
            with self.subTest(unverified_weight=invalid):
                contributions = [{**parts[0], "samples": invalid}, *parts[1:]]
                report = quality_gate.assess(context, aggregated, self.seed, contributions)
                self.assertEqual(report["decision"], "quarantine")
                self.assertEqual(report["samples"], 0)
                self.assertIn(
                    "unverified_samples",
                    [r for s in report["sites"].values() for r in s["reasons"]],
                )

        destination = self.root / "unpublished.safetensors"
        with (
            patch("workshop_ml.averaging.aggregate", return_value=[np.array([np.inf])]),
            self.assertRaisesRegex(ValueError, "Invalid aggregated tensor"),
        ):
            average_checkpoints(
                self.network(),
                self.seed,
                [p["path"] for p in parts],
                destination,
                lambda *_: None,
                [p["samples"] for p in parts],
            )
        self.assertFalse(destination.exists())

    def test_one_hospital_veto_preserves_last_flower_broadcast_and_records_an_alert(self):
        gamma_policy = self.policy("gamma")
        config = json.loads(gamma_policy.read_text())
        config["limits"]["relative_update"] = 0.02
        gamma_policy.write_text(json.dumps(config))
        tokens = {s: f"train-{s}" for s in SITES}
        snapshots = {s: segmentation_inventory(dataset_at_site(self.root / s)) for s in SITES}
        with patch.dict(os.environ, {"FLOWER_SITE_TOKENS": json.dumps(tokens)}):
            review = RoundReview(self.network(), "synthetic-study", self.root)
        strategy = StudyAverage(review, min_fit_clients=3)

        def updates(number, weights):
            results = []
            for site, arrays in weights.items():
                snapshot = snapshots[site]
                result = FitRes(
                    status=Status(code=Code.OK, message=""),
                    parameters=ndarrays_to_parameters(arrays),
                    num_examples=snapshot["samples"],
                    metrics={
                        "site": site,
                        "inventory": json.dumps(snapshot),
                        "signature": signature(
                            tokens[site], f"{review.run}.{number}", site, snapshot, arrays
                        ),
                    },
                )
                results.append((None, result))
            return results

        initial = [p.detach().numpy().copy() for p in review.model.parameters()]
        initial[-1] += 0.01
        broadcast, _ = strategy.aggregate_fit(1, updates(1, dict.fromkeys(SITES, initial)), [])
        released = parameters_to_ndarrays(broadcast)
        last_checkpoint = review.parent
        last_digest = file_hash(last_checkpoint)
        changed = [p.copy() for p in released]
        changed[-1] += 0.25
        proposals = {"alpha": released, "beta": released, "gamma": changed}
        with self.assertRaisesRegex(ValueError, "quarantined"):
            strategy.aggregate_fit(2, updates(2, proposals), [])
        self.assertEqual(review.parent, last_checkpoint)
        self.assertEqual(file_hash(review.parent), last_digest)
        for parameter, expected in zip(review.model.parameters(), released, strict=True):
            np.testing.assert_array_equal(parameter.detach().numpy(), expected)

        client = MlflowClient(tracking_uri=self.uri)
        experiment = client.get_experiment_by_name("aimer/model-quality")
        alerts = client.search_runs([experiment.experiment_id])
        self.assertEqual(len(alerts), 1)
        tags = alerts[0].data.tags
        self.assertEqual(tags["aimer.decision"], "quarantine")
        self.assertEqual(tags["aimer.round"], "2")
        self.assertEqual(tags["aimer.checkpoint"], file_hash(self.root / "gamma.safetensors"))
        self.assertEqual(tags["aimer.reference"], last_digest)
        self.assertEqual(tags["site.gamma.reasons"], "update_norm")
        self.assertEqual(
            [tags[f"site.{s}.reasons"] for s in ("alpha", "beta")], ["passed", "passed"]
        )
        self.assertGreater(alerts[0].data.metrics["site.gamma.relative_update"], 0.02)
        retry, _ = strategy.aggregate_fit(2, updates(2, dict.fromkeys(SITES, released)), [])
        for tensor, expected in zip(parameters_to_ndarrays(retry), released, strict=True):
            np.testing.assert_array_equal(tensor, expected)

    def test_counting_holdout_blocks_an_untrained_detector_on_one_scanner(self):
        from ultralytics import YOLO

        from workshop_ml.site_training import detector_identity

        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(7)
            detector = YOLO(str(HERE / "tiny.yaml"))
        detector.model.names = {0: "cell", 1: "marker"}
        untrained = {k: v.clone() for k, v in detector.model.state_dict().items()}
        detector.model.load_state_dict(load_file(str(HERE / "phantoms.safetensors")))
        trained = {k: v.clone() for k, v in detector.model.float().state_dict().items()}
        template = self.root / "trusted.pt"
        detector.save(template)
        pin_fixture(template)

        labels = [[0, 16, 16, 32, 32], [1, 38, 34, 54, 50]]
        image, annotation = self.root / "enrolled.png", self.root / "boxes.json"
        render(64, 64, labels, 31).save(image)
        annotation.write_text(json.dumps(labels))
        snapshot = inventory([(image, annotation, [1, 1])], 2, 1)
        header = {**detector_identity(detector), **metadata(snapshot), "training_examples": "1"}
        reference = self.root / "reference-count.safetensors"
        save_file(trained, str(reference), metadata=header)
        save_file(untrained, str(self.candidate), metadata=header)
        for site in SITES:
            path = (
                policy(self.root, site, "count", reference, snapshot, [image], "fields")
                / "policy.json"
            )
            config = json.loads(path.read_text())
            config["limits"]["relative_update"] = 100
            if site == "gamma":
                config["limits"].update(recall=0, mae=0)
                config["holdout"][0]["device"] = "scanner_c"
            path.write_text(json.dumps(config))
        self.ctx.update(profile="count", dataset="fields")
        with patch.dict(
            os.environ,
            {"COUNT_WEIGHTS": str(template), "COUNT_WEIGHTS_SHA256": file_hash(template)},
        ):
            self.assertEqual(quality_gate.assess(self.ctx, reference)["decision"], "approved")
            report = quality_gate.assess(self.ctx, self.candidate)
        self.assertEqual(report["decision"], "quarantine")
        gamma = report["sites"]["gamma"]
        self.assertCountEqual(
            gamma["reasons"], ["regression.scanner_c.recall", "regression.scanner_c.mae"]
        )
        self.assertLess(
            gamma["metrics"]["scanner_c.recall.candidate"],
            gamma["metrics"]["scanner_c.recall.reference"],
        )
        self.assertGreater(
            gamma["metrics"]["scanner_c.mae.candidate"], gamma["metrics"]["scanner_c.mae.reference"]
        )
        for site in ("alpha", "beta"):
            self.assertEqual(report["sites"][site]["reasons"], [])

    def test_aggregate_reconstruction_checks_frozen_integer_buffers(self):
        def network(*_):
            model = self.network()
            model.register_buffer("observations", torch.tensor(0))
            return model

        training.save_model(network(), self.seed, "resnet18", "unet")
        parts = []
        for site in SITES:
            path = self.root / f"{site}.safetensors"
            snapshot = segmentation_inventory(dataset_at_site(self.root / site))
            training.save_model(network(), path, "resnet18", "unet", 1, metadata(snapshot))
            parts.append({"site": site, "path": path, "samples": 1})
        aggregate = self.root / "aggregate.safetensors"
        average_checkpoints(
            network(), self.seed, [p["path"] for p in parts], aggregate, lambda *_: None, [1, 1, 1]
        )
        context = {**self.ctx, "aggregate": True, "origin": "round"}
        with patch.object(training, "network", network):
            self.assertEqual(
                quality_gate.assess(context, aggregate, self.seed, parts)["decision"], "approved"
            )
            with safe_open(aggregate, framework="pt") as source:
                header = source.metadata()
            state = load_file(str(aggregate))
            state["observations"] += 1
            save_file(state, str(self.candidate), metadata=header)
            self.assertEqual(validation.relative_update(self.candidate, aggregate), 0)
            report = quality_gate.assess(context, self.candidate, self.seed, parts)
        self.assertEqual(report["decision"], "quarantine")
        reasons = [reason for site in report["sites"].values() for reason in site["reasons"]]
        self.assertEqual(reasons, ["aggregation_mismatch"])
        self.assertEqual(set(report["leave_one_out"]), set(SITES))
        for sites in report["leave_one_out"].values():
            self.assertEqual(set(sites), set(SITES))
            self.assertTrue(all(not evidence["reasons"] for evidence in sites.values()))
