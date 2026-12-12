import io
from unittest.mock import MagicMock, patch
from uuid import uuid4

from botocore.exceptions import ClientError
from django.contrib import admin
from django.test import override_settings
from django.urls import reverse
from django.utils.translation import gettext

from . import jobs, reviews, storage
from .admin import ModelStudyAdmin, StudySiteInline
from .models import ImagingJob, ModelStudy
from .test_release import approved
from .tests import HospitalFixtures


@override_settings(WORKER_TOKENS={"alpha": "first", "beta": "second", "gamma": "third"})
class StudyTests(HospitalFixtures):
    def setUp(self):
        super().setUp()
        self.a = self.login(self.alice, "alpha.localhost")
        self.b = self.login(self.bob, "beta.localhost")
        self.c = self.login(self.carol, "gamma.localhost")
        self.seed = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            state="done",
            review=approved(),
            lease=uuid4(),
            inputs=[{"image": {"key": "private-patient", "suffix": ".png"}}],
        )
        self.base = "/workshop/etudes/"
        self.form = {
            "seed": str(self.seed.pk),
            "mode": "individual",
            "poisoning_profile": "v2",
            "title": "Histology study",
            "participants": "alpha.localhost, beta.localhost",
            "rounds": "1",
        }
        self.s3 = MagicMock()
        self.s3.generate_presigned_url.side_effect = lambda method, Params, ExpiresIn: (
            "https://objects/" + Params["Key"]
        )
        self.s3.get_object.return_value = {"Body": io.BytesIO(b"frozen")}
        for module in (storage, jobs):
            patcher = patch.object(module, "client", return_value=self.s3)
            patcher.start()
            self.addCleanup(patcher.stop)

    def start(self, mode, **kwargs):
        response = self.a.post(self.base, {**self.form, "mode": mode, **kwargs})
        self.assertEqual(response.status_code, 302)
        study = ModelStudy.objects.get(pk=response.url.rstrip("/").split("/")[-1])
        return study, response.url

    def join(self, browser, url, data="private-cases"):
        return browser.post(url, {"dataset": data, "epochs": 1})

    def finish(self, tenant, job, success=True, *, veto=None, digest="a" * 64):
        self.assertEqual(
            jobs.update(
                tenant,
                job["id"],
                {"lease": job["lease"], "action": "progress", "completed": 1, "total": 1},
            )[0],
            200,
        )
        action = "done" if success else "failed"
        self.assertEqual(
            jobs.update(tenant, job["id"], {"lease": job["lease"], "action": action})[0], 200
        )
        if success:
            assignment = reviews.claim()
            self.assertEqual(assignment["id"], job["id"])
            report = approved(
                assignment["origin"], baseline="a" * 64, aggregate=assignment["aggregate"]
            )
            report["digest"] = digest
            chosen = ModelStudy.objects.get(training_jobs__pk=job["id"]).poisoning_profile
            if chosen:
                self.assertEqual(assignment["poisoning_profile"], chosen)
                report["poisoning_profile"] = chosen
                for entry in report["sites"].values():
                    entry["poisoning_profile"] = chosen
            else:
                self.assertNotIn("poisoning_profile", assignment)
            if veto:
                site, reason = veto
                report["sites"][site]["reasons"] = [reason]
                report["decision"] = "quarantine"
            self.assertEqual(reviews.decide(job["id"], assignment["lease"], report), 200)

    def test_profile_selection_benchmark_and_edit_before_enrolment(self):
        create = self.a.get(self.base)
        self.assertEqual(create.context["form"]["poisoning_profile"].value(), "v2")
        for value in ("719", "700", "118", "84"):
            self.assertContains(create, value)
        for invalid in ("", "v1", "unknown"):
            response = self.a.post(self.base, {**self.form, "poisoning_profile": invalid})
            self.assertEqual(response.status_code, 400)
            self.assertIn("poisoning_profile", response.context["form"].errors)
        self.assertFalse(ModelStudy.objects.exists())

        study, url = self.start("successive", poisoning_profile="v3")
        edit = url + "edit/"
        self.assertEqual(self.a.get(edit).context["form"]["poisoning_profile"].value(), "v3")
        self.assertEqual(self.b.post(edit, self.form).status_code, 404)
        self.assertEqual(self.a.post(edit, self.form).status_code, 302)
        study.refresh_from_db()
        self.assertEqual(study.poisoning_profile, "v2")
        self.assertEqual(self.join(self.a, url).status_code, 302)
        self.assertEqual(
            self.a.post(edit, {**self.form, "poisoning_profile": "v3"}).status_code, 400
        )
        study.refresh_from_db()
        self.assertEqual(study.poisoning_profile, "v2")
        self.assertEqual(self.b.get(url).context["study"].poisoning_profile, "v2")

    def test_v3_review_requires_evidence_from_every_hospital_before_release(self):
        study, url = self.start("individual", poisoning_profile="v3")
        self.join(self.b, url)
        work = jobs.claim(self.beta)
        jobs.update(
            self.beta,
            work["id"],
            {"lease": work["lease"], "action": "progress", "completed": 1, "total": 1},
        )
        self.assertEqual(
            jobs.update(self.beta, work["id"], {"lease": work["lease"], "action": "done"})[0], 200
        )
        assignment = reviews.claim()
        self.assertEqual(assignment["parent_model"]["sha256"], self.seed.review["digest"])
        self.assertEqual(assignment["poisoning_profile"], "v3")
        report = approved("beta", baseline="a" * 64)
        lease = assignment["lease"]
        self.assertEqual(reviews.decide(work["id"], lease, report), 400)
        report["poisoning_profile"] = "v3"
        for entry in report["sites"].values():
            entry["poisoning_profile"] = "v3"
        report["sites"]["gamma"]["poisoning_profile"] = "v2"
        self.assertEqual(reviews.decide(work["id"], lease, report), 400)
        self.assertEqual(study.training_jobs.get().state, ImagingJob.State.REVIEW)
        report["sites"]["gamma"]["poisoning_profile"] = "v3"
        self.assertEqual(reviews.decide(work["id"], lease, report), 200)
        self.assertEqual(study.training_jobs.get().state, ImagingJob.State.DONE)

    def test_existing_study_can_continue_under_its_enrolled_policy(self):
        study = ModelStudy.objects.create(title="Existing study", seed=self.seed, mode="individual")
        url = f"{self.base}{study.pk}/"
        edit = url + "edit/"
        self.assertEqual(self.a.get(edit).context["form"]["poisoning_profile"].value(), "")
        self.assertEqual(self.a.post(edit, {**self.form, "poisoning_profile": ""}).status_code, 302)
        self.assertEqual(self.join(self.b, url).status_code, 302)
        self.finish(self.beta, jobs.claim(self.beta))
        self.assertEqual(study.training_jobs.get().state, ImagingJob.State.DONE)

    def test_assignment_withholds_the_parent_url_without_a_reviewed_digest(self):
        study, url = self.start("individual")
        self.join(self.b, url)
        job = study.training_jobs.get()
        for record in (
            {},
            {"decision": "approved", "digest": 1},
            {"decision": "quarantine", "digest": "a" * 64},
        ):
            with self.subTest(record=record):
                self.seed.review = record
                self.seed.save(update_fields=["review"])
                self.s3.generate_presigned_url.reset_mock()
                assignment = storage.assignment(ImagingJob.objects.get(pk=job.pk))
                self.assertEqual(
                    assignment["parent_model"], {"id": str(self.seed.pk), "sha256": None, "url": ""}
                )
                self.s3.generate_presigned_url.assert_not_called()

    def test_independent_models_authorization_retry_and_lineage(self):
        study, url = self.start("individual")
        self.s3.copy_object.assert_called_once()
        self.assertContains(self.b.get(self.base), study.title)
        self.assertEqual(self.b.post(self.base, self.form).status_code, 400)
        self.assertEqual(self.c.get(url).status_code, 404)
        self.assertEqual(self.c.get(url + "result/").status_code, 404)
        self.assertEqual(self.join(self.c, url).status_code, 404)
        self.assertEqual(self.join(self.b, url, "../foreign").status_code, 400)
        for browser in (self.a, self.b, self.b):
            self.assertEqual(self.join(browser, url).status_code, 302)
        self.assertEqual(study.training_jobs.count(), 2)
        a, b = jobs.claim(self.alpha), jobs.claim(self.beta)
        self.assertEqual(a["parent_model"], b["parent_model"])
        self.assertIn("/checkpoints/", b["parent_model"]["url"])
        self.assertNotIn("private-patient", str(b))
        self.assertEqual(b["inputs"], [])
        self.finish(self.beta, b, False)
        self.join(self.b, url)
        retry = jobs.claim(self.beta)
        self.assertNotEqual(retry["lease"], b["lease"])
        self.finish(self.beta, retry)
        self.finish(self.alpha, a)
        self.assertEqual(self.a.get(f"/workshop/result/{b['id']}/").status_code, 404)
        self.assertEqual(self.b.get(url + "result/").status_code, 404)
        self.assertContains(self.b.get(url), "Télécharger ma version")
        self.assertEqual(
            self.b.post(
                self.base, {**self.form, "seed": b["id"], "participants": "alpha.localhost"}
            ).status_code,
            302,
        )

    def test_successive_jobs_use_previous_checkpoint_and_authorized_final(self):
        study, url = self.start("successive")
        self.assertEqual(self.join(self.b, url).status_code, 400)
        self.join(self.a, url)
        a = jobs.claim(self.alpha)
        self.finish(self.alpha, a)
        self.join(self.b, url)
        b = jobs.claim(self.beta)
        self.assertEqual(b["parent_model"]["id"], a["id"])
        self.finish(self.beta, b)
        page = self.a.get(url)
        self.assertContains(page, "Télécharger le modèle commun")
        self.assertContains(page, f'<th scope="col">{gettext("Step")}</th>', html=True)
        self.assertNotContains(page, f'<th scope="col">{gettext("Round")}</th>', html=True)
        self.assertEqual([position for _, position in page.context["contributions"]], [1, 2])
        for browser in (self.a, self.b):
            self.assertEqual(browser.get(url + "result/").status_code, 200)
        self.assertEqual(self.c.get(url + "result/").status_code, 404)

    def test_contribution_card_requires_a_review_and_a_consultable_local_job(self):
        study, url = self.start("individual")
        self.join(self.b, url)
        job = study.training_jobs.get()
        card = reverse("website:card", args=[job.pk])
        for state, review in ((ImagingJob.State.DONE, {}), (ImagingJob.State.REVIEW, approved())):
            with self.subTest(state=state):
                study.training_jobs.update(state=state, review=review)
                self.assertNotContains(self.b.get(url), card)
                self.assertEqual(self.b.get(card).status_code, 404)
        study.training_jobs.update(state=ImagingJob.State.DONE)
        self.assertContains(self.b.get(url), f'href="{card}"', count=1)
        self.assertNotContains(self.a.get(url), card)
        self.assertEqual(self.c.get(url).status_code, 404)

    def test_flower_rounds_wait_for_all_three_sites_and_resume_after_failure(self):
        study, url = self.start(
            "average", rounds="2", participants="gamma.localhost,beta.localhost,alpha.localhost"
        )
        self.assertNotContains(self.a.get(url), '<table aria-labelledby="contribution-heading">')
        for browser in (self.a, self.b, self.c):
            self.assertEqual(self.join(browser, url).status_code, 302)
        for iteration in (1, 2):
            a = jobs.claim(self.alpha)
            b = jobs.claim(self.beta)
            c = jobs.claim(self.gamma)
            self.assertEqual(a["parent_model"], b["parent_model"])
            self.assertEqual(a["parent_model"], c["parent_model"])
            self.finish(self.beta, b)
            self.assertIsNone(jobs.claim(self.beta))
            self.finish(self.alpha, a)
            self.assertIsNone(jobs.claim(self.alpha))
            self.finish(self.gamma, c)
            aggregate = jobs.claim(self.alpha)
            self.assertEqual(len(aggregate["contributions"]), 3)
            self.assertEqual(aggregate["dataset"], "")
            if iteration == 1:
                self.finish(self.alpha, aggregate, False)
                self.assertEqual(
                    self.b.post(url + "action/", {"action": "retry-aggregate"}).status_code, 404
                )
                self.assertContains(self.a.get(url), "Relancer")
                self.assertEqual(
                    self.a.post(url + "action/", {"action": "retry-aggregate"}).status_code, 302
                )
                aggregate = jobs.claim(self.alpha)
            self.finish(self.alpha, aggregate)
        self.assertEqual(study.training_jobs.count(), 8)
        round_order = [
            (False, self.gamma.pk),
            (False, self.beta.pk),
            (False, self.alpha.pk),
            (True, self.alpha.pk),
        ]
        for browser, hospital in ((self.a, self.alpha), (self.b, self.beta), (self.c, self.gamma)):
            page = browser.get(url)
            rows = [job for job, _ in page.context["contributions"]]
            self.assertEqual(
                [(job.iteration, job.aggregate, job.hospital_id) for job in rows],
                [
                    (iteration, aggregate, site)
                    for iteration in (1, 2)
                    for aggregate, site in round_order
                ],
            )
            for index, job in enumerate(rows, start=1):
                self.assertContains(
                    page, f'<td id="stage-{index}">{job.iteration}/2</td>', count=1, html=True
                )
                href = reverse("website:card", args=[job.pk])
                self.assertContains(
                    page, f'href="{href}"', count=int(job.hospital_id == hospital.pk)
                )
            self.assertNotContains(page, "private-cases")
            self.assertNotContains(page, "private-patient")
            self.assertEqual(browser.get(url + "result/").status_code, 200)
        self.assertIsNone(jobs.claim(self.alpha))

    def test_quarantined_aggregate_blocks_download_reuse_and_next_round_at_all_three_hospitals(
        self,
    ):
        study, url = self.start(
            "average", rounds="2", participants="alpha.localhost,beta.localhost,gamma.localhost"
        )
        participants = ((self.a, self.alpha), (self.b, self.beta), (self.c, self.gamma))
        for browser, _ in participants:
            self.assertEqual(self.join(browser, url).status_code, 302)
        digests = {
            hospital.review_site: str(i) * 64 for i, (_, hospital) in enumerate(participants, 1)
        }
        for _, hospital in participants:
            self.finish(hospital, jobs.claim(hospital), digest=digests[hospital.review_site])

        aggregate = jobs.claim(self.alpha)
        self.assertEqual(
            {item["site"]: item["sha256"] for item in aggregate["contributions"]}, digests
        )
        pk = aggregate["id"]
        self.finish(self.alpha, aggregate, veto=("beta", "aggregation_mismatch"))
        reviewed = study.training_jobs.get(pk=pk)
        clean = approved(baseline=self.seed.review["digest"], aggregate=True)
        self.assertEqual(reviews.decide(pk, str(reviewed.review_lease), clean), 409)
        self.assertEqual(reviewed.state, ImagingJob.State.QUARANTINE)
        self.assertFalse(study.training_jobs.filter(iteration=2).exists())
        self.s3.reset_mock()
        for browser, hospital in participants:
            with self.subTest(hospital=hospital.schema_name):
                page = browser.get(url)
                card = reverse("website:card", args=[pk])
                self.assertContains(page, f'href="{card}"', count=int(hospital == self.alpha))
                self.assertEqual(
                    browser.get(card).status_code, 200 if hospital == self.alpha else 404
                )
                self.assertNotContains(page, '>2/2</td>')
                self.assertIsNone(jobs.claim(hospital))
                self.assertEqual(browser.get(url + "result/").status_code, 404)
                self.assertEqual(browser.get(f"/workshop/result/{pk}/").status_code, 404)
        self.assertEqual(self.a.post(self.base, {**self.form, "seed": pk}).status_code, 400)
        self.s3.generate_presigned_url.assert_not_called()
        self.s3.get_object.assert_not_called()

    def test_quarantined_local_version_is_isolated_in_an_individual_study(self):
        study, url = self.start(
            "individual", participants="alpha.localhost,beta.localhost,gamma.localhost"
        )
        for browser in (self.a, self.b, self.c):
            self.assertEqual(self.join(browser, url).status_code, 302)
        for hospital in (self.alpha, self.beta, self.gamma):
            assignment = jobs.claim(hospital)
            self.finish(
                hospital,
                assignment,
                veto=("alpha", "class_drift") if hospital == self.beta else None,
            )
        refused = study.training_jobs.get(hospital=self.beta)
        self.assertEqual(refused.state, ImagingJob.State.QUARANTINE)
        self.assertEqual(study.training_jobs.filter(state=ImagingJob.State.DONE).count(), 2)
        for browser in (self.a, self.b, self.c):
            self.assertEqual(browser.get(f"/workshop/result/{refused.pk}/").status_code, 404)
        self.assertEqual(
            self.b.post(self.base, {**self.form, "seed": str(refused.pk)}).status_code, 400
        )
        for browser, hospital in ((self.a, self.alpha), (self.c, self.gamma)):
            self.assertEqual(
                browser.get(
                    f"/workshop/result/{study.training_jobs.get(hospital=hospital).pk}/"
                ).status_code,
                200,
            )

    def test_quarantined_predecessor_halts_a_successive_study(self):
        study, url = self.start(
            "successive", participants="alpha.localhost,beta.localhost,gamma.localhost"
        )
        self.assertEqual(self.join(self.a, url).status_code, 302)
        self.finish(self.alpha, jobs.claim(self.alpha))
        self.assertEqual(self.join(self.b, url).status_code, 302)
        self.finish(self.beta, jobs.claim(self.beta), veto=("gamma", "regression.scanner.dice"))
        self.assertEqual(self.join(self.c, url).status_code, 400)
        self.assertFalse(study.training_jobs.filter(hospital=self.gamma).exists())
        self.assertIsNone(jobs.claim(self.gamma))
        for browser in (self.a, self.b, self.c):
            self.assertEqual(browser.get(url + "result/").status_code, 404)

    def test_study_management_and_local_detector(self):
        self.assertContains(self.a.get(self.base), "Partager un modèle")
        for values in (
            {"participants": "unknown.localhost"},
            {"participants": "beta.localhost,beta.localhost"},
            {"participants": "alpha.localhost"},
            {"rounds": 2},
            {"mode": "average", "participants": "beta.localhost"},
        ):
            self.assertEqual(self.a.post(self.base, {**self.form, **values}).status_code, 400)
        study, url = self.start("individual", participants="beta.localhost")
        self.assertEqual(self.join(self.a, url).status_code, 404)
        self.assertEqual(self.b.get(url + "edit/").status_code, 404)
        self.assertEqual(self.a.get(url + "edit/").status_code, 200)
        self.assertEqual(self.b.post(url + "action/", {"action": "decline"}).status_code, 302)
        self.assertContains(self.a.get(url), "Invitation déclinée")
        self.assertEqual(self.join(self.b, url).status_code, 400)
        self.assertEqual(self.a.post(url + "edit/", self.form).status_code, 302)
        self.join(self.b, url)
        self.assertEqual(self.a.post(url + "edit/", self.form).status_code, 400)
        job = jobs.claim(self.beta)
        self.assertEqual(self.b.post(url + "action/", {"action": "cancel"}).status_code, 404)
        self.assertEqual(self.a.post(url + "action/", {"action": "cancel"}).status_code, 302)
        self.assertEqual(
            jobs.update(self.beta, job["id"], {"lease": job["lease"], "action": "heartbeat"})[0],
            409,
        )
        cancelled = self.b.get(url)
        self.assertContains(cancelled, "Étude annulée")
        self.assertContains(cancelled, ImagingJob.State.CANCELLED.label)
        self.assertNotContains(cancelled, 'value="retry-aggregate"')
        self.assertNotContains(cancelled, reverse("website:card", args=[job["id"]]))
        self.assertNotContains(cancelled, f'<th scope="col">{gettext("Round")}</th>', html=True)
        self.assertEqual(
            self.a.post(
                "/workshop/", {"task": "train_counter", "dataset": "slides", "epochs": 1}
            ).status_code,
            302,
        )
        self.assertEqual(jobs.claim(self.alpha)["dataset"], "slides")
        self.assertEqual(
            self.a.post(
                "/workshop/", {"task": "train_counter", "dataset": "../slides"}
            ).status_code,
            400,
        )
        self.s3.copy_object.side_effect = ClientError(
            {"Error": {"Code": "503", "Message": "offline"}}, "CopyObject"
        )
        self.seed.checkpoint_shared = False
        self.seed.save(update_fields=["checkpoint_shared"])
        self.assertEqual(self.a.post(self.base, self.form).status_code, 400)
        registry = ModelStudyAdmin(ModelStudy, admin.site)
        self.assertEqual(registry.origin(study), self.alpha.name)
        self.assertFalse(registry.has_add_permission(None))
        self.assertFalse(registry.has_delete_permission(None))
        self.assertFalse(StudySiteInline(ModelStudy, admin.site).has_add_permission(None))
        registry.cancel_studies(None, ModelStudy.objects.all())
        self.alpha.add_user(self.member)
        guest = self.login(self.member, "alpha.localhost")
        self.assertEqual(guest.get(url).status_code, 403)
        self.assertEqual(guest.post(self.base, self.form).status_code, 403)
