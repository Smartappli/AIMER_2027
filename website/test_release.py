import copy
import json
from datetime import timedelta
from itertools import product
from typing import Any
from unittest.mock import patch
from uuid import uuid4

from django.test import Client as Browser
from django.test import override_settings
from django.utils import formats, timezone, translation

from . import imaging_views, reviews
from .models import ImagingJob, ModelStudy
from .tests import HospitalFixtures

SITES = ("alpha", "beta", "gamma")


def approved(origin="alpha", baseline="hospital-reference", aggregate=False, count=False):
    metrics = ("mae", "recall") if count else ("dice",)
    sites: dict[str, dict[str, Any]] = {
        site: {
            "reasons": [],
            "policy_digest": str(i + 1) * 64,
            "samples": 1 if site == origin else 0,
            "metrics": {
                "relative_update": 0.02,
                **{
                    f"scanner.{metric}.{kind}": 0.9
                    for metric in metrics
                    for kind in ("reference", "candidate")
                },
            },
        }
        for i, site in enumerate(SITES)
    }
    sites[origin]["metrics"]["class_shift"] = 0.0
    sites[origin]["data_version"] = "cohort-v1"
    return {
        "digest": "a" * 64,
        "policy": "v1",
        "baseline": baseline,
        "sites": sites,
        "samples": 3 if aggregate else 1,
        "decision": "approved",
    }


@override_settings(WORKER_TOKENS={"alpha": "trainer"}, MODEL_REVIEW_TOKEN="release-fixture")
class ReleaseTests(HospitalFixtures):
    def test_three_small_holdout_warnings_block_download_at_the_portal(self):
        lease = self.reviewer.post(self.base + "claim/").json()["job"]["lease"]
        report = approved()
        for site in SITES[:2]:
            report["sites"][site]["metrics"]["scanner.dice.candidate"] = 0.878
            report["sites"][site]["holdout_warnings"] = ["three_sites.dice"]
        # Two weak warnings alone cannot justify a quarantine.
        self.assertEqual(
            reviews.decide(self.job.pk, lease, {**report, "decision": "quarantine"}), 400
        )
        third = report["sites"]["gamma"]
        third["metrics"]["scanner.dice.candidate"] = 0.878
        third["holdout_warnings"] = ["three_sites.dice", "three_sites.dice"]
        self.assertEqual(reviews.decide(self.job.pk, lease, report), 400)
        third["holdout_warnings"] = ["three_sites.dice"]
        self.assertEqual(reviews.decide(self.job.pk, lease, report), 400)
        report["decision"] = "quarantine"
        self.assertEqual(reviews.decide(self.job.pk, lease, report), 200)
        self.job.refresh_from_db()
        self.assertEqual(self.job.state, ImagingJob.State.QUARANTINE)
        self.assertEqual(self.owner.get(f"/workshop/result/{self.job.pk}/").status_code, 404)
        history = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(
            history,
            "<li><strong>Quorum reached</strong> · dice · "
            "Hospital votes (recorded / required) 3 / 3 · alpha, beta, gamma</li>",
            html=True,
        )
        card = self.owner.get(f"/workshop/validation/{self.job.pk}/card/").json()
        properties = {item["name"]: item["value"] for item in card["additionalProperty"]}
        self.assertEqual(properties["holdout.three_sites.dice.votes"], 3)
        self.assertEqual(properties["holdout.three_sites.dice.quorum"], 3)
        evidence = json.loads(card["subjectOf"]["text"])
        self.assertEqual(
            [(site["site"], site["holdout_warnings"], site["reasons"]) for site in evidence],
            [(site, ["three_sites.dice"], []) for site in SITES],
        )

    def test_below_quorum_warnings_are_shown_separately_for_each_rule(self):
        report = approved()
        report["sites"]["alpha"]["holdout_warnings"] = ["dice", "three_sites.dice"]
        report["sites"]["beta"]["holdout_warnings"] = ["three_sites.dice"]
        report["sites"]["gamma"]["holdout_warnings"] = []
        self.assertEqual(reviews.decide(self.job.pk, reviews.claim()["lease"], report), 200)
        history = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(history, "Approved for release")
        for result in ("1 / 2 · alpha", "2 / 3 · alpha, beta"):
            self.assertContains(
                history,
                "<li><strong>Below quorum</strong> · dice · "
                f"Hospital votes (recorded / required) {result}</li>",
                html=True,
            )
        self.assertNotContains(history, "Quorum reached")
        card = self.owner.get(f"/workshop/validation/{self.job.pk}/card/").json()
        for entry in json.loads(card["subjectOf"]["text"]):
            self.assertEqual(
                entry["holdout_warnings"], report["sites"][entry["site"]]["holdout_warnings"]
            )

    def test_legacy_partial_review_keeps_reason_codes_without_inferring_votes(self):
        report = approved()
        report["decision"] = "quarantine"
        codes = ["insufficient_reference", "corroborated.three_sites.dice", "local_review"]
        report["sites"]["alpha"] = {"metrics": {}, "reasons": codes, "notes": "private-note"}
        self.assertEqual(reviews.decide(self.job.pk, reviews.claim()["lease"], report), 200)
        history = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(history, "This report lists no holdout warning votes.")
        self.assertNotContains(history, "Quorum reached")
        self.assertContains(history, "The reference data were insufficient for evaluation.")
        for code in codes:
            self.assertContains(history, f"<code>{code}</code>", html=True)
        card = self.owner.get(f"/workshop/validation/{self.job.pk}/card/").json()
        evidence = json.loads(card["subjectOf"]["text"])
        self.assertEqual(evidence[0], {"site": "alpha", "metrics": {}, "reasons": codes})
        self.assertTrue(all("holdout_warnings" not in entry for entry in evidence))
        self.assertNotIn("private-note", str(card))

    @override_settings(MODEL_REVIEW_SITES=("north-hospital", "coastal", "university"))
    def test_release_uses_enrolled_hospital_slug_for_provenance(self):
        self.alpha.slug = "north-hospital"
        self.alpha.save(update_fields=["slug"])
        assignment = self.reviewer.post(self.base + "claim/").json()["job"]
        self.assertEqual(assignment["origin"], "north-hospital")
        report = approved()
        report["sites"] = dict(
            zip(("north-hospital", "coastal", "university"), report["sites"].values(), strict=True)
        )
        self.assertEqual(reviews.decide(self.job.pk, assignment["lease"], report), 200)

    @override_settings(FEDERATION_REQUIRE_FHE=True)
    def test_secure_federation_cannot_release_an_unattested_checkpoint(self):
        self.job.task = ImagingJob.Task.FEDERATED
        self.job.save(update_fields=["task"])
        job = self.reviewer.post(self.base + "claim/").json()["job"]
        report = approved()
        self.assertEqual(reviews.decide(self.job.pk, job["lease"], report), 400)
        report.update(secure_round="4" * 64, baseline="5" * 64)
        for field in ("secure_round", "baseline"):
            self.assertEqual(
                reviews.decide(self.job.pk, job["lease"], {**report, field: int(report[field])}),
                400,
            )
        self.assertEqual(reviews.decide(self.job.pk, job["lease"], report), 200)

    def setUp(self):
        super().setUp()
        self.owner = self.login(self.alice, "alpha.localhost")
        self.base = "/api/v1/model-reviews/"
        self.reviewer = Browser(HTTP_HOST="localhost", HTTP_AUTHORIZATION="Bearer release-fixture")
        self.job = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            state="review",
            lease=uuid4(),
            checkpoint_shared=True,
        )
        s3 = patch("website.storage.client").start()
        self.addCleanup(patch.stopall)
        s3.return_value.generate_presigned_url.return_value = "https://objects.invalid/frozen"

    def test_release_api_lease_evidence_and_quarantine(self):
        url = self.base + str(self.job.pk) + "/"
        self.assertEqual(self.owner.get(f"/workshop/result/{self.job.pk}/").status_code, 404)
        for token in ("trainer", "", "unknown"):
            self.assertEqual(
                self.reviewer.post(
                    self.base + "claim/", HTTP_AUTHORIZATION="Bearer " + token
                ).status_code,
                403,
            )
        with override_settings(MODEL_REVIEW_TOKEN="trainer"):
            self.assertEqual(
                self.reviewer.post(
                    self.base + "claim/", HTTP_AUTHORIZATION="Bearer trainer"
                ).status_code,
                403,
            )
        self.assertEqual(
            self.reviewer.post(url, "[]", content_type="application/json").status_code, 400
        )
        job = self.reviewer.post(self.base + "claim/").json()["job"]
        self.assertIsNone(self.reviewer.post(self.base + "claim/").json()["job"])
        report = approved()

        def decide(payload, lease=job["lease"]):
            return self.reviewer.post(
                url, {"lease": lease, "report": payload}, content_type="application/json"
            ).status_code

        self.assertEqual(decide(report, str(uuid4())), 409)
        changes: tuple[dict[str, Any], ...] = (
            {"sites": {}},
            {"decision": "quarantine"},
            {"digest": "invalid"},
            {"digest": int("1" * 64)},
            {"policy": "v2"},
            {"samples": 0},
            {"baseline": "other"},
        )
        for change in changes:
            self.assertEqual(decide({**report, **change}), 400)
        broken = copy.deepcopy(report)
        broken["sites"]["gamma"]["metrics"] = {}
        self.assertEqual(decide(broken), 400)
        for field, value in (
            ("samples", True),
            ("samples", 2),
            ("data_version", ""),
            ("data_version", ["cohort"]),
        ):
            with self.subTest(field=field, value=value):
                broken = copy.deepcopy(report)
                broken["sites"]["alpha"][field] = value
                self.assertEqual(decide(broken), 400)
        blocked = copy.deepcopy(report)
        blocked["sites"]["gamma"]["reasons"] = ["regression.scanner.dice"]
        blocked["decision"] = "quarantine"
        self.job.refresh_from_db()
        self.assertIsNone(self.job.review_recorded_at)
        self.assertEqual(decide(blocked), 200)
        self.job.refresh_from_db()
        first_recorded_at = self.job.review_recorded_at
        self.assertIsNotNone(first_recorded_at)
        self.assertEqual(decide(blocked), 200)
        self.assertEqual(decide(report), 409)
        self.job.refresh_from_db()
        self.assertEqual(self.job.review_recorded_at, first_recorded_at)
        self.assertEqual(self.owner.get(f"/workshop/result/{self.job.pk}/").status_code, 404)
        self.assertNotContains(self.owner.get("/workshop/etudes/"), f'value="{self.job.pk}"')
        self.assertContains(self.owner.get("/workshop/validation/"), "regression.scanner.dice")
        self.assertEqual(
            self.login(self.bob, "beta.localhost")
            .get(f"/workshop/validation/{self.job.pk}/card/")
            .status_code,
            404,
        )

    def test_reclaimed_lease_card_and_comparable_trend(self):
        job = reviews.claim()
        ImagingJob.objects.filter(pk=self.job.pk).update(
            review_expires=timezone.now() - timedelta(seconds=1)
        )
        self.assertEqual(reviews.decide(self.job.pk, job["lease"], approved()), 409)
        new = reviews.claim()
        self.assertNotEqual(job["lease"], new["lease"])
        self.assertEqual(reviews.decide(self.job.pk, new["lease"], approved()), 200)
        second = ImagingJob.objects.create(
            hospital=self.alpha,
            parent_model=self.job,
            task="segment",
            state="review",
            lease=uuid4(),
            checkpoint_shared=True,
        )
        lease = reviews.claim()["lease"]
        report = approved(baseline="a" * 64)
        self.assertEqual(reviews.decide(second.pk, lease, {**report, "baseline": "other"}), 400)
        changed_policy = copy.deepcopy(report)
        changed_policy["sites"]["gamma"]["policy_digest"] = "0" * 64
        self.assertEqual(reviews.decide(second.pk, lease, changed_policy), 400)
        report["sites"]["gamma"]["metrics"]["scanner.dice.candidate"] = 0.95
        report["sites"]["gamma"]["metrics"]["scanner.dice.reference"] = 0.8
        recorded_at = second.created + timedelta(minutes=1)
        with patch("website.reviews.timezone.now", return_value=recorded_at):
            self.assertEqual(reviews.decide(second.pk, lease, report), 200)
        with timezone.override("Europe/Brussels"), translation.override("en"):
            history = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
            for timestamp in (second.created, recorded_at):
                local = timezone.localtime(timestamp)
                shown = formats.date_format(local, "SHORT_DATETIME_FORMAT")
                self.assertContains(
                    history,
                    f'<time datetime="{local.isoformat()}">{shown} {local.tzname()}</time>',
                    html=True,
                )
        row = history.context["rows"][0]
        self.assertEqual((row["job"], row["previous_job"]), (second, self.job))
        self.assertAlmostEqual(row["reference_delta"], 0.15)
        self.assertAlmostEqual(row["delta"], 0.05)
        self.assertContains(history, "Candidate minus reference")
        self.assertContains(
            history, f'<a href="/workshop/validation/{self.job.pk}/card/">Previous run</a>'
        )
        self.assertContains(history, "0.000")
        card = self.owner.get(f"/workshop/validation/{second.pk}/card/").json()
        second.refresh_from_db()
        self.assertEqual(second.review_recorded_at, recorded_at)
        self.assertEqual(card["dateCreated"], second.created.isoformat())
        self.assertEqual(card["subjectOf"]["dateCreated"], recorded_at.isoformat())
        self.assertEqual(card["@id"], card["prov:wasDerivedFrom"]["@id"])
        self.assertNotIn("objects.invalid", str(card))

    def test_replaying_a_legacy_review_leaves_its_recording_time_unknown(self):
        lease = reviews.claim()["lease"]
        report = approved()
        ImagingJob.objects.filter(pk=self.job.pk).update(state=ImagingJob.State.DONE, review=report)
        self.assertEqual(reviews.decide(self.job.pk, lease, report), 200)
        card = self.owner.get(f"/workshop/validation/{self.job.pk}/card/").json()
        self.assertNotIn("dateCreated", card["subjectOf"])
        self.assertEqual(card["dateCreated"], self.job.created.isoformat())
        history = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(history, "<dt>Review decision recorded</dt>", html=True)
        self.assertContains(history, "<dd>Not available</dd>", html=True)

    def test_card_exports_only_the_training_settings_used_by_each_operation(self):
        architecture = {"encoder": "resnet34", "decoder": "fpn"}
        epochs = {"configured local epochs": 7}
        for task, aggregate, expected in (
            ("segment", False, {**epochs, **architecture}),
            ("federated", False, {**epochs, **architecture}),
            ("train_counter", False, epochs),
            ("count", False, {}),
            ("segment", True, {}),
            ("train_counter", True, {}),
        ):
            with self.subTest(task=task, aggregate=aggregate):
                job = ImagingJob.objects.create(
                    hospital=self.alpha,
                    task=task,
                    state="done",
                    aggregate=aggregate,
                    epochs=7,
                    **architecture,
                    review=approved(count=task == "train_counter"),
                    dataset="private-dataset",
                    inputs=[{"image": {"key": "private-image"}}],
                )
                card = self.owner.get(
                    f"/workshop/validation/{job.pk}/card/", HTTP_ACCEPT_LANGUAGE="en"
                ).json()
                properties = {p["name"]: p["value"] for p in card["additionalProperty"]}
                operation = "aggregation" if aggregate else task
                self.assertEqual(
                    properties, {"operation": operation, "release decision": "approved", **expected}
                )
                self.assertNotIn("private-", str(card))
                if aggregate:
                    self.assertEqual(card["name"], f"Aggregation · {job.pk}")

    def test_only_owning_hospital_can_acknowledge_a_quarantine_once(self):
        path = f"/workshop/validation/{self.job.pk}/acknowledge/"
        self.assertEqual(self.owner.get(path).status_code, 405)
        self.assertEqual(self.owner.post(path).status_code, 404)
        report = approved()
        report["decision"] = "quarantine"
        report["sites"]["alpha"] = {"metrics": {}, "reasons": ["insufficient_reference"]}
        self.assertEqual(reviews.decide(self.job.pk, reviews.claim()["lease"], report), 200)

        self.alpha.add_user(self.member)
        self.assertEqual(self.login(self.member, "alpha.localhost").post(path).status_code, 403)
        self.assertEqual(self.login(self.bob, "beta.localhost").post(path).status_code, 404)
        browser = Browser(enforce_csrf_checks=True, HTTP_HOST="alpha.localhost")
        browser.cookies = self.owner.cookies.copy()
        self.assertEqual(browser.post(path).status_code, 403)
        self.job.refresh_from_db()
        self.assertIsNone(self.job.quarantine_acknowledged_at)

        history = "/workshop/validation/"
        self.assertContains(self.owner.get(history, HTTP_ACCEPT_LANGUAGE="fr"), path)
        self.assertRedirects(self.owner.post(path), f"{history}#review-{self.job.pk}")
        self.job.refresh_from_db()
        first = self.job.quarantine_acknowledged_at
        self.assertIsNotNone(first)
        self.assertEqual(self.job.quarantine_acknowledged_by_id, self.alice.pk)
        self.assertEqual(self.owner.post(path).status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.quarantine_acknowledged_at, first)
        self.assertEqual(self.job.review, report)
        self.assertEqual(self.job.state, ImagingJob.State.QUARANTINE)
        page = self.owner.get(history, HTTP_ACCEPT_LANGUAGE="fr")
        self.assertContains(page, "Quarantaine prise en charge le")
        self.assertNotContains(page, path)
        self.assertEqual(self.owner.get(f"/workshop/result/{self.job.pk}/").status_code, 404)
        self.assertNotContains(self.owner.get("/workshop/etudes/"), f'value="{self.job.pk}"')

    def test_ownership_transfer_before_acknowledgement_prevents_the_write(self):
        self.job.state = ImagingJob.State.QUARANTINE
        self.job.review = {"decision": "quarantine"}
        self.job.save(update_fields=["state", "review"])

        async def transfer_after_owner_check(request):
            await imaging_views.require_owner(request)
            await type(self.alpha).objects.filter(pk=self.alpha.pk).aupdate(owner=self.bob)

        with patch("website.learning.require_owner", side_effect=transfer_after_owner_check):
            response = self.owner.post(f"/workshop/validation/{self.job.pk}/acknowledge/")
        self.assertEqual(response.status_code, 404)
        self.job.refresh_from_db()
        self.assertIsNone(self.job.quarantine_acknowledged_at)

    def test_partial_quarantine_renders_missing_values_and_keeps_comparable_runs_separate(self):
        self.assertEqual(reviews.decide(self.job.pk, reviews.claim()["lease"], approved()), 200)
        partial = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            state="review",
            lease=uuid4(),
            checkpoint_shared=True,
        )
        report = approved()
        report["decision"] = "quarantine"
        alpha, beta = report["sites"]["alpha"], report["sites"]["beta"]
        for site in (alpha, beta):
            site["reasons"] = ["insufficient_reference"]
        report["sites"]["gamma"].update(
            reasons=["duplicate_holdout_image"], metrics={"relative_update": 0.0}
        )
        del alpha["policy_digest"], alpha["metrics"]["scanner.dice.reference"]
        beta["policy_digest"] = []
        del beta["metrics"]["scanner.dice.candidate"]
        self.assertEqual(reviews.decide(partial.pk, reviews.claim()["lease"], report), 200)

        final = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            state="review",
            lease=uuid4(),
            checkpoint_shared=True,
        )
        report = approved()
        report["sites"]["gamma"]["policy_digest"] = "0" * 64
        self.assertEqual(reviews.decide(final.pk, reviews.claim()["lease"], report), 200)
        response = self.owner.get("/workshop/validation/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(response, "Not available")
        self.assertContains(response, "The same image file appears more than once")
        self.assertContains(response, "<code>duplicate_holdout_image</code>", html=True)
        rows = {(row["job"], row["site"]): row for row in response.context["rows"]}
        self.assertIsNone(rows[partial, "alpha"]["reference"])
        self.assertIsNone(rows[partial, "beta"]["value"])
        for site in ("alpha", "beta"):
            self.assertIsNone(rows[partial, site]["reference_delta"])
            self.assertIsNone(rows[partial, site]["previous_job"])
            self.assertIsNone(rows[partial, site]["delta"])
            self.assertEqual(rows[final, site]["previous_job"], self.job)
        self.assertIsNone(rows[final, "gamma"]["delta"])
        self.assertNotContains(
            self.login(self.bob, "beta.localhost").get("/workshop/validation/"), str(partial.pk)
        )

    def test_aggregate_requires_a_study_and_counts_from_the_same_reviewed_round(self):
        seed = ImagingJob.objects.create(
            hospital=self.alpha, task="segment", state="done", review=approved()
        )
        study = ModelStudy.objects.create(
            title="Weight verification", mode="average", seed=seed, rounds=1
        )
        for hospital in (self.alpha, self.beta, self.gamma):
            ImagingJob.objects.create(
                hospital=hospital,
                task="segment",
                model_study=study,
                iteration=1,
                state="done",
                review=approved(hospital.schema_name),
            )
        ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            model_study=study,
            iteration=2,
            state="done",
            review=approved(),
        )
        report = approved(baseline=seed.review["digest"], aggregate=True)
        for enrolled_study in (None, study):
            with self.subTest(study_present=enrolled_study is not None):
                lease = uuid4()
                aggregate = ImagingJob.objects.create(
                    hospital=self.alpha,
                    task="segment",
                    state="review",
                    iteration=1,
                    aggregate=True,
                    parent_model=seed,
                    model_study=enrolled_study,
                    review_lease=lease,
                    review_expires=timezone.now() + timedelta(minutes=5),
                )
                self.assertEqual(
                    reviews.decide(aggregate.pk, str(lease), {**report, "samples": 4}), 400
                )
                aggregate.refresh_from_db()
                self.assertEqual(aggregate.state, ImagingJob.State.REVIEW)
                self.assertEqual(
                    reviews.decide(aggregate.pk, str(lease), report), 200 if enrolled_study else 400
                )

    def test_every_combination_of_pass_veto_or_missing_review_across_three_hospitals(self):
        for outcome in product(("pass", "veto", "missing"), repeat=3):
            with self.subTest(outcome=outcome):
                lease = uuid4()
                job = ImagingJob.objects.create(
                    hospital=self.alpha,
                    task="segment",
                    state="review",
                    review_lease=lease,
                    review_expires=timezone.now() + timedelta(minutes=5),
                )
                url = self.base + str(job.pk) + "/"
                report = approved()
                for site, vote in zip(SITES, outcome, strict=True):
                    if vote == "veto":
                        report["sites"][site]["reasons"] = ["update_norm"]
                    elif vote == "missing":
                        del report["sites"][site]
                if "veto" in outcome:
                    self.assertEqual(
                        self.reviewer.post(
                            url,
                            {"lease": str(lease), "report": report},
                            content_type="application/json",
                        ).status_code,
                        400,
                    )
                    report["decision"] = "quarantine"
                response = self.reviewer.post(
                    url, {"lease": str(lease), "report": report}, content_type="application/json"
                )
                if "missing" in outcome:
                    self.assertEqual(response.status_code, 400)
                    expected = ImagingJob.State.REVIEW
                else:
                    self.assertEqual(response.status_code, 200)
                    expected = (
                        ImagingJob.State.QUARANTINE if "veto" in outcome else ImagingJob.State.DONE
                    )
                job.refresh_from_db()
                self.assertEqual(job.state, expected)
                self.assertEqual(job.review, {} if expected == ImagingJob.State.REVIEW else report)

    def test_detection_exercise_explains_equal_counts_and_undefined_rates(self):
        self.alpha.add_user(self.member)
        browser = self.login(self.member, "alpha.localhost")
        path = "/workshop/demo/"
        for language, title, warning in (
            (
                "en",
                "Compare precision and recall",
                "The totals agree. A false detection offsets a missed object.",
            ),
            (
                "fr",
                "Comparer la précision et le rappel",
                "Les totaux coïncident. Une fausse détection compense un objet manqué.",
            ),
            (
                "nl",
                "Precisie en sensitiviteit vergelijken",
                "De aantallen zijn gelijk. Een foutieve detectie compenseert een gemist object.",
            ),
            (
                "de",
                "Präzision und Sensitivität vergleichen",
                "Die Summen stimmen überein. Ein Fehlalarm gleicht ein übersehenes Objekt aus.",
            ),
        ):
            browser.post("/language/", {"language": language})
            page = browser.post(path, {"threshold": "50"})
            self.assertContains(page, title)
            self.assertContains(page, warning)
            self.assertContains(page, "<dd>3/4 (75 %)</dd>", count=2)
            self.assertEqual(page.context["stage"], 0)
        for threshold, precision, recall in (
            ("35", "4/5 (80 %)", "4/4 (100 %)"),
            ("60", "3/3 (100 %)", "3/4 (75 %)"),
            ("80", "2/2 (100 %)", "2/4 (50 %)"),
        ):
            page = browser.post(path, {"threshold": threshold})
            self.assertFalse(page.context["compensating_errors"])
            self.assertContains(page, f"<dd>{precision}</dd>")
            self.assertContains(page, f"<dd>{recall}</dd>")
        browser.post("/language/", {"language": "en"})
        with patch("website.learning.FIELD", ((1, 1, 10, True),)):
            page = browser.get(path)
            self.assertContains(page, "<dd>Not available</dd>", count=1)
            self.assertContains(page, "<dd>0/1 (0 %)</dd>")
        with patch("website.learning.FIELD", ((1, 1, 90, False),)):
            page = browser.get(path)
            self.assertContains(page, "<dd>Not available</dd>", count=1)
            self.assertContains(page, "<dd>0/1 (0 %)</dd>")

    def test_exercise_feedback_shows_local_change_and_protocol_after_answering(self):
        self.alpha.add_user(self.member)
        browser = self.login(self.member, "alpha.localhost")
        path = "/workshop/demo/"
        browser.post(path, {"step": "count", "answer": "1"})
        self.assertNotContains(browser.get(path), "Gamma · -13")
        messages = (
            ("en", "Loss exceeds five points", "Different protocol", "."),
            ("fr", "Baisse supérieure à cinq points", "Protocole différent", ","),
            ("nl", "Daling van meer dan vijf punten", "Ander protocol", ","),
            ("de", "Rückgang um mehr als fünf Punkte", "Anderes Protokoll", ","),
        )
        for lang, loss, _, sep in messages:
            browser.post("/language/", {"language": lang})
            page = browser.post(path, {"step": "release", "answer": "share"})
            self.assertEqual(page.context["stage"], 1)
            self.assertContains(page, f"Gamma · -13 · <strong>{loss}</strong>")
            self.assertContains(page, f"-4{sep}67")
            self.assertNotContains(page, "1/8 =")
        browser.post(path, {"step": "release", "answer": "hold"})
        self.assertContains(browser.get(path), "Gamma · -13")
        self.assertNotContains(browser.get(path), "1/8 =")
        for lang, _, different, sep in messages:
            browser.post("/language/", {"language": lang})
            page = browser.post(path, {"step": "benchmark", "answer": "C"})
            self.assertEqual(page.context["stage"], 2)
            self.assertContains(page, f"A (v1) · 4/10 = 0{sep}400")
            self.assertContains(page, f"B (v1) · 2/10 = 0{sep}200")
            self.assertContains(page, f"C (v2) · 1/8 = 0{sep}125 · <strong>{different}</strong>")
        browser.post(path, {"step": "benchmark", "answer": "B"})
        complete = browser.get(path)
        self.assertEqual(complete.context["stage"], 3)
        self.assertContains(complete, "Gamma · -13")
        self.assertContains(complete, "1/8 =")
        browser.post(path, {"action": "reset"})
        self.assertNotContains(browser.get(path), "Gamma · -13")

    def test_exercise_uses_strict_loss_limit_and_compares_only_measurable_runs_against_a(self):
        self.alpha.add_user(self.member)
        browser = self.login(self.member, "alpha.localhost")
        browser.post("/language/", {"language": "en"})
        path = "/workshop/demo/"
        browser.post(path, {"step": "count", "answer": "1"})
        with patch("website.learning.HOSPITAL_DICE", (("Alpha", 90, 85),)):
            page = browser.post(path, {"step": "release", "answer": "hold"})
            self.assertContains(page, "Every hospital meets the rule")
            self.assertEqual(
                browser.post(path, {"step": "release", "answer": "share"}).status_code, 302
            )
        runs = (("D", "v1", 0, 0), ("C", "v2", 0, 7), ("B", "v1", 2, 5), ("A", "v1", 4, 10))
        with patch("website.learning.RUNS", runs):
            page = browser.post(path, {"step": "benchmark", "answer": "B"})
            self.assertContains(page, "D (v1) · Not available")
            self.assertContains(page, "No improvement over A")
            self.assertContains(page, "Different protocol")
            self.assertEqual(
                browser.post(path, {"step": "benchmark", "answer": "none"}).status_code, 302
            )

    def test_four_languages_and_exercise_progress_is_separate_from_real_jobs(self):
        self.alpha.add_user(self.member)
        browser = self.login(self.member, "alpha.localhost")
        path = "/workshop/demo/"
        for lang, title, caption in (
            ("en", "Practice workshop", "Synthetic field and detection scores (%)"),
            ("fr", "Workshop de démonstration", "Champ synthétique et scores de détection (%)"),
            ("de", "Übungsworkshop", "Synthetisches Bildfeld und Erkennungswerte (%)"),
            ("nl", "Oefenworkshop", "Synthetisch veld en detectiescores (%)"),
        ):
            browser.post("/language/", {"language": lang})
            page = browser.get(path)
            self.assertContains(page, title)
            self.assertContains(page, caption)
        self.assertEqual(browser.get("/workshop/validation/").status_code, 403)
        self.assertEqual(
            browser.post(path, {"step": "release", "answer": "hold"}).context["stage"], 0
        )
        self.assertEqual(
            browser.post(path, {"step": "count", "threshold": "60", "answer": "2"}).context[
                "feedback"
            ],
            False,
        )
        lower_threshold = browser.post(path, {"threshold": "35"})
        self.assertEqual(lower_threshold.context["detections"], 5)
        self.assertContains(lower_threshold, "Geannoteerd object · Gedetecteerd", count=4)
        self.assertContains(lower_threshold, "Achtergrond · Gedetecteerd", count=1)
        for step, answer in (("count", "1"), ("release", "hold"), ("benchmark", "B")):
            self.assertEqual(browser.post(path, {"step": step, "answer": answer}).status_code, 302)
        self.assertEqual(browser.get(path).context["stage"], 3)
        self.assertEqual(self.owner.get(path).context["stage"], 0)
        browser.post(path, {"action": "reset"})
        self.assertEqual(browser.get(path).context["stage"], 0)
        self.assertEqual(ImagingJob.objects.count(), 1)
