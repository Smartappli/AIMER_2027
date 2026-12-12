from datetime import timedelta
from uuid import uuid4

from django.utils import timezone

from .models import ImagingJob
from .test_release import approved
from .tests import HospitalFixtures


class JobArchiveTests(HospitalFixtures):
    url = "/workshop/jobs/"

    def setUp(self):
        super().setUp()
        self.owner = self.login(self.alice, self.alpha_domain.domain)

    def test_find_an_older_result_and_preserve_filters_across_timestamp_ties(self):
        jobs = ImagingJob.objects.bulk_create(
            [ImagingJob(hospital=self.alpha, task="count", state="done") for _ in range(52)]
        )
        ImagingJob.objects.filter(hospital=self.alpha).update(created=timezone.now())
        expected = sorted((job.pk for job in jobs), reverse=True)
        filters = {"task": "count", "state": "done"}
        first = self.owner.get(self.url, filters)
        self.assertEqual([job.pk for job in first.context["page"]], expected[:50])
        self.assertContains(first, 'href="?task=count&amp;state=done&amp;page=2"')
        second = self.owner.get(self.url, {**filters, "page": 2})
        self.assertEqual([job.pk for job in second.context["page"]], expected[50:])
        target = expected[-1]
        found = self.owner.get(self.url, {**filters, "job": str(target)})
        self.assertEqual([job.pk for job in found.context["page"]], [target])
        self.assertContains(found, f"/workshop/result/{target}/")
        self.assertNotContains(found, f"/validation/{target}/card/")
        self.assertNotContains(found, f"#review-{target}")
        self.assertContains(self.owner.get("/workshop/"), self.url)

    def test_filter_effective_queue_state_and_aggregation_and_expose_reviewed_outputs(self):
        expired = ImagingJob.objects.create(hospital=self.alpha, task="segment", state="running")
        running = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            state="running",
            expires=timezone.now() + timedelta(hours=1),
        )
        report = approved(aggregate=True)
        report["decision"] = "quarantine"
        report["sites"]["alpha"]["reasons"] = ["update_norm"]
        aggregate = ImagingJob.objects.create(
            hospital=self.alpha,
            task="segment",
            aggregate=True,
            state="quarantine",
            review=report,
        )
        for state, expected in (("queued", expired), ("running", running)):
            response = self.owner.get(self.url, {"task": "segment", "state": state})
            self.assertEqual([job.pk for job in response.context["page"]], [expected.pk])
        response = self.owner.get(self.url, {"task": "aggregate"})
        self.assertEqual([job.pk for job in response.context["page"]], [aggregate.pk])
        card = f"/workshop/validation/{aggregate.pk}/card/"
        self.assertContains(response, card)
        self.assertEqual(self.owner.get(card).json()["identifier"], str(aggregate.pk))
        self.assertContains(response, f'href="/workshop/validation/#review-{aggregate.pk}"')
        history = self.owner.get("/workshop/validation/")
        self.assertContains(history, f'id="review-{aggregate.pk}"')
        self.assertContains(history, "<code>update_norm</code>", html=True)
        self.assertNotContains(response, f"/workshop/result/{aggregate.pk}/")

    def test_scope_and_invalid_filters(self):
        other = ImagingJob.objects.create(
            hospital=self.beta, task="segment", state="done", review=approved()
        )
        for candidate in (other.pk, uuid4()):
            response = self.owner.get(self.url, {"job": candidate})
            self.assertEqual(list(response.context["page"]), [])
            self.assertNotContains(response, f"/workshop/result/{candidate}/")
            self.assertNotContains(response, f"#review-{candidate}")
        for field in ("job", "task", "state"):
            response = self.owner.get(self.url, {field: "invalid"})
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.context["form"].errors)
            self.assertIsNone(response.context["page"])
        self.alpha.add_user(self.member)
        member = self.login(self.member, self.alpha_domain.domain)
        self.assertEqual(member.get(self.url).status_code, 403)
        self.assertEqual(self.owner.post(self.url).status_code, 405)

    def test_only_finalized_reviews_link_to_the_matching_html_report(self):
        reviewed = ImagingJob.objects.create(
            hospital=self.alpha, task="segment", state="done", review=approved()
        )
        pending = ImagingJob.objects.create(
            hospital=self.alpha, task="segment", state="review", review=approved()
        )
        page = self.owner.get(self.url, HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(
            page,
            f'<a href="/workshop/validation/#review-{reviewed.pk}">Read validation report</a>',
            html=True,
        )
        self.assertNotContains(page, f"#review-{pending.pk}")
        history = self.owner.get("/workshop/validation/")
        self.assertContains(history, f'id="review-{reviewed.pk}"')
        self.assertNotContains(history, f'id="review-{pending.pk}"')
