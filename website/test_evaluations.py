from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

import httpx
from django.db import connection
from django.test import Client as Browser
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from tenant_users.tenants.tasks import provision_tenant

from .models import Client, HospitalBallot, RecommendationPanel
from .tests import HospitalFixtures


class BlindEvaluationTests(HospitalFixtures):
    def setUp(self):
        super().setUp()
        self.admin = self.login(self.operator, "localhost", "/admin/login/")
        self.admin_url = "/admin/website/recommendationpanel/add/"
        self.invitation = {
            "question": "polyp segmentation",
            "goal": "segmentation",
            "hospitals": [self.alpha.pk, self.beta.pk, self.gamma.pk],
        }
        reference = {
            "id": "1505.04597",
            "url": "https://arxiv.org/abs/1505.04597",
            "title": "U-Net paper",
            "studies": [
                {
                    "reviewed": True,
                    "publication_id": "1505.04597",
                    "version": "v1",
                    "title": "Study A",
                    "fields": {
                        "metrics": {
                            "status": "reported",
                            "value": "Synthetic score",
                            "passages": [
                                {
                                    "url": "https://arxiv.org/pdf/1505.04597v1#page=6",
                                    "page": 6,
                                    "locator": "Table 1",
                                    "quote": "Example passage",
                                }
                            ],
                        },
                        "external_validation": {"status": "not_documented"},
                    },
                }
            ],
        }
        choice = {"library": "smp", "model": "unet", "references": [reference]}
        self.packet = {
            "edition": "catalogue-v1",
            "arms": {"hybrid": [choice], "multiagent": [choice | {"model": "unetplusplus"}]},
        }
        self.scores = {"a_relevance": 1, "a_evidence": 2, "b_relevance": 3, "b_evidence": 4}

    def create_panel(self, **overrides):
        invitation = self.invitation | overrides
        with patch("website.evaluations.httpx.post") as fetch:
            fetch.return_value.json.return_value = self.packet
            result = self.admin.post(self.admin_url, invitation)
            self.assertEqual(result.status_code, 302)
            self.assertEqual(
                fetch.call_args.kwargs["json"],
                {"q": invitation["question"], "goal": invitation["goal"]},
            )
        return RecommendationPanel.objects.get(question=invitation["question"])

    def test_sites_vote_in_isolation_and_only_three_votes_reveal_the_methods(self):
        panel = self.create_panel()
        self.assertEqual(str(panel), "polyp segmentation")
        self.assertEqual(panel.edition, self.packet["edition"])
        panel_url = f"/admin/website/recommendationpanel/{panel.pk}/change/"
        self.assertContains(self.admin.get(panel_url), "catalogue-v1")
        self.assertEqual(self.admin.post(panel_url, self.invitation).status_code, 403)
        ballots = [panel.ballots.get(hospital=site) for site in (self.alpha, self.beta, self.gamma)]
        self.assertEqual(len({tuple(b.arm_order) for b in ballots}), 2)
        paths = [reverse("website:ballot", args=[b.pk]) for b in ballots]
        browsers = [
            self.login(user, domain.domain)
            for user, domain in (
                (self.alice, self.alpha_domain),
                (self.bob, self.beta_domain),
                (self.carol, self.gamma_domain),
            )
        ]
        lang = {"HTTP_ACCEPT_LANGUAGE": "en"}
        self.assertEqual(Browser(HTTP_HOST=self.alpha_domain.domain).get(paths[0]).status_code, 302)
        for i, (browser, path) in enumerate(zip(browsers, paths, strict=True)):
            index = browser.get("/modeles/evaluations/", **lang)
            self.assertContains(index, path)
            self.assertContains(index, "<small>Segmentation · Open for scoring</small>", html=True)
            self.assertNotContains(index, paths[(i + 1) % 3])
            self.assertNotContains(index, panel.edition)
            self.assertEqual(browser.get(paths[(i + 1) % 3]).status_code, 404)
            response = browser.get(path, **lang)
            self.assertContains(response, "Recommendation A")
            self.assertContains(response, "Example passage")
            self.assertContains(response, "https://arxiv.org/pdf/1505.04597v1#page=6")
            self.assertNotContains(response, "Hybrid retrieval")
            self.assertNotContains(response, "multiagent")
            self.assertNotContains(response, "catalogue-v1")
            order = [item[1][0]["model"] for item in response.context["alternatives"]]
            self.assertEqual(
                order, [item[1][0]["model"] for item in browser.get(path).context["alternatives"]]
            )
            self.assertIn("no-store", response["Cache-Control"])
        alpha, beta, gamma = browsers
        self.assertEqual(alpha.post(paths[0], self.scores | {"a_relevance": 6}).status_code, 400)
        self.assertEqual(
            alpha.post(paths[0], self.scores | {"hospital": self.beta.pk}).status_code, 400
        )
        self.assertEqual(
            alpha.post(paths[0], self.scores | {"a_evidence": ["2", "4"]}).status_code, 400
        )
        self.assertEqual(alpha.post(paths[0], self.scores).status_code, 302)
        index_url = reverse("website:evaluations")
        for browser, state in ((alpha, "Waiting for other hospitals"), (beta, "Open for scoring")):
            page = browser.get(index_url, **lang)
            self.assertContains(page, f"<small>Segmentation · {state}</small>", html=True)
        self.assertEqual(alpha.post(paths[0], self.scores).status_code, 302)
        self.assertEqual(alpha.post(paths[0], self.scores | {"a_evidence": 5}).status_code, 409)
        self.beta.add_user(self.alice)
        shared = self.login(self.alice, self.beta_domain.domain)
        self.assertEqual(shared.post(paths[1], self.scores).status_code, 409)
        self.assertEqual(beta.post(paths[1], self.scores).status_code, 302)
        for browser, path in zip(browsers, paths, strict=True):
            hidden = browser.get(path, **lang)
            self.assertNotContains(hidden, "Mean scores from three hospitals")
            self.assertNotContains(hidden, panel.edition)
            self.assertNotContains(hidden, "Hybrid retrieval")
            self.assertNotContains(browser.get(index_url, {"status": "ready"}, **lang), path)
        self.assertEqual(gamma.post(paths[2], self.scores).status_code, 302)
        for browser, path, ballot in zip(browsers, paths, ballots, strict=True):
            index = browser.get(index_url, {"status": "ready", "goal": "segmentation"}, **lang)
            self.assertContains(index, path)
            self.assertContains(index, "<small>Segmentation · Results available</small>", html=True)
            result = browser.get(path, **lang)
            self.assertContains(result, "Mean scores from three hospitals")
            self.assertContains(result, "Hybrid retrieval")
            self.assertContains(result, "Graph retrieval with evidence review")
            self.assertContains(result, panel.edition)
            self.assertContains(result, "<dd>Segmentation</dd>", html=True)
            self.assertContains(result, "Evaluation opened")
            self.assertNotContains(result, "Score each recommendation from 1")
            self.assertNotContains(result, "Submit hospital scores")
            for row, arm in zip(result.context["results"], ballot.arm_order, strict=True):
                expected = sum(1 if b.arm_order[0] == arm else 3 for b in ballots) / 3
                self.assertAlmostEqual(row["relevance"], expected)
                self.assertAlmostEqual(row["evidence"], expected + 1)

    def test_csv_opens_after_three_submissions_and_agrees_across_hospitals(self):
        panel = self.create_panel()
        ballots = [panel.ballots.get(hospital=site) for site in (self.alpha, self.beta, self.gamma)]
        hospitals = [
            self.login(user, site.domain)
            for user, site in (
                (self.alice, self.alpha_domain),
                (self.bob, self.beta_domain),
                (self.carol, self.gamma_domain),
            )
        ]
        paths = [reverse("website:ballot-results", args=[b.pk]) for b in ballots]
        self.assertEqual(Browser(HTTP_HOST=self.alpha_domain.domain).get(paths[0]).status_code, 302)
        for i, (browser, ballot) in enumerate(zip(hospitals, ballots, strict=True)):
            path = reverse("website:ballot", args=[ballot.pk])
            self.assertNotContains(browser.get(path), paths[i])
            pending = browser.get(paths[i])
            self.assertEqual(pending.status_code, 404)
            self.assertIn("no-store", pending["Cache-Control"])
            self.assertEqual(browser.post(path, self.scores).status_code, 302)

        lines = ["panel_id,method,hospitals,mean_relevance,mean_evidence"]
        for arm in ("hybrid", "multiagent"):
            mean = sum(1 if b.arm_order[0] == arm else 3 for b in ballots) / 3
            lines.append(f"{panel.pk},{arm},3,{mean:.2f},{mean + 1:.2f}")
        expected = ("\r\n".join(lines) + "\r\n").encode()
        for i, (browser, ballot) in enumerate(zip(hospitals, ballots, strict=True)):
            with self.subTest(ballot=ballot.pk):
                page = browser.get(reverse("website:ballot", args=[ballot.pk]))
                self.assertContains(page, f'href="{paths[i]}"')
                self.assertEqual(browser.get(paths[(i + 1) % 3]).status_code, 404)
                self.assertEqual(browser.post(paths[i]).status_code, 405)
                result = browser.get(paths[i], HTTP_ACCEPT_LANGUAGE="fr")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result["Content-Type"], "text/csv; charset=utf-8")
                self.assertEqual(
                    result["Content-Disposition"],
                    f'attachment; filename="aimer-evaluation-{panel.pk}.csv"',
                )
                self.assertIn("no-store", result["Cache-Control"])
                self.assertEqual(result.content, expected)
                index = browser.get(
                    reverse("website:evaluations"), {"panel": panel.pk, "status": "ready"}
                )
                self.assertEqual([b.pk for b, _ in index.context["rows"]], [ballot.pk])

    def test_invitation_filters_are_cumulative_and_scoped_to_the_hospital(self):
        panel = self.create_panel()
        RecommendationPanel.objects.filter(pk=panel.pk).update(
            created=panel.created - timedelta(days=365)
        )
        alpha = self.login(self.alice, self.alpha_domain.domain)
        index = reverse("website:evaluations")
        lang = {"HTTP_ACCEPT_LANGUAGE": "en"}
        path = reverse("website:ballot", args=[panel.ballots.get(hospital=self.alpha).pk])
        self.assertEqual(alpha.post(path, self.scores).status_code, 302)
        other = self.create_panel(question="tissue classification", goal="classification")
        delta, _ = provision_tenant("Clinic Delta", "delta", self.member, schema_name="delta")
        foreign = self.create_panel(
            question="private panel title", hospitals=[self.beta.pk, self.gamma.pk, delta.pk]
        )
        with CaptureQueriesContext(connection) as queries:
            all_panels = alpha.get(index, **lang)
        self.assertContains(all_panels, other.question)
        self.assertContains(all_panels, panel.question)
        self.assertNotContains(all_panels, foreign.question)
        self.assertEqual(
            sum('FROM "website_hospitalballot"' in query["sql"] for query in queries), 1
        )
        for ballot, _ in all_panels.context["rows"]:
            self.assertIn("ratings", ballot.get_deferred_fields())
            self.assertIn("snapshots", ballot.panel.get_deferred_fields())
        for query, visible, hidden in (
            ({"panel": panel.pk}, panel, other),
            ({"panel": panel.pk, "goal": "segmentation", "status": "waiting"}, panel, other),
            ({"panel": other.pk, "status": "open"}, other, panel),
            ({"status": "waiting"}, panel, other),
            ({"goal": "classification"}, other, panel),
            ({"goal": "segmentation", "status": "waiting"}, panel, other),
            ({"goal": "classification", "status": "open"}, other, panel),
        ):
            with self.subTest(query=query):
                page = alpha.get(index, query, **lang)
                self.assertContains(page, visible.question)
                self.assertNotContains(page, hidden.question)
                self.assertNotContains(page, foreign.question)
                self.assertNotContains(page, self.bob.email)
        for query in (
            {"status": "waiting", "goal": "classification"},
            {"panel": panel.pk, "goal": "classification"},
            {"panel": panel.pk, "status": "open"},
            {"panel": foreign.pk},
            {"panel": uuid4()},
        ):
            with self.subTest(query=query):
                empty = alpha.get(index, query, **lang)
                self.assertContains(empty, "No evaluations match these filters.")
                self.assertContains(empty, "Clear filters")
                self.assertNotContains(empty, foreign.question)
        for query in ({"goal": "unknown"}, {"status": "invalid"}, {"panel": "invalid"}):
            invalid = alpha.get(index, query, **lang)
            self.assertEqual(invalid.status_code, 400)
            self.assertNotContains(invalid, panel.question, status_code=400)

    def test_invalid_or_ineligible_invitations_leave_no_partial_panel(self):
        with patch("website.evaluations.httpx.post") as fetch:
            self.assertContains(
                self.admin.get(self.admin_url, HTTP_ACCEPT_LANGUAGE="en"), "Participating hospitals"
            )
            for variation in (
                {"question": "contact@example.test"},
                {"hospitals": [self.alpha.pk, self.alpha.pk, self.gamma.pk]},
            ):
                self.assertEqual(
                    self.admin.post(self.admin_url, self.invitation | variation).status_code, 200
                )
            Client.objects.filter(pk=self.gamma.pk).update(
                institution_type=Client.InstitutionType.UNIVERSITY
            )
            self.assertEqual(self.admin.post(self.admin_url, self.invitation).status_code, 200)
            fetch.assert_not_called()
            self.assertFalse(RecommendationPanel.objects.exists())
            university = self.login(self.carol, self.gamma_domain.domain)
            self.assertEqual(university.get("/modeles/evaluations/").status_code, 403)
            Client.objects.filter(pk=self.gamma.pk).update(
                institution_type=Client.InstitutionType.HOSPITAL
            )
            fetch.return_value.json.return_value = {}
            self.assertContains(
                self.admin.post(self.admin_url, self.invitation, HTTP_ACCEPT_LANGUAGE="en"),
                "Two complete recommendations",
            )
            fetch.return_value.json.return_value = {
                "edition": "catalogue-v1",
                "arms": {"hybrid": [], "multiagent": []},
            }
            self.assertContains(
                self.admin.post(self.admin_url, self.invitation, HTTP_ACCEPT_LANGUAGE="en"),
                "Two complete recommendations",
            )
            fetch.side_effect = httpx.ConnectError("unavailable")
            self.assertEqual(self.admin.post(self.admin_url, self.invitation).status_code, 200)
            self.assertFalse(HospitalBallot.objects.exists())
            self.assertFalse(RecommendationPanel.objects.exists())

    def test_catalogue_rejects_personal_input_before_internal_http_and_requires_csrf(self):
        browser = self.login(self.alice, self.alpha_domain.domain)
        with patch("website.imaging_views.httpx.AsyncClient") as knowledge:
            for method in (browser.post, browser.get):
                rejected = method(
                    "/modeles/",
                    {"goal": "count", "public_query": "study@example.test"},
                    HTTP_ACCEPT_LANGUAGE="en",
                )
                self.assertEqual(rejected.status_code, 400)
                self.assertNotIn(b"study@example.test", rejected.content)
                self.assertNotIn(b"study%40example.test", rejected.content)
            self.assertEqual(browser.get("/modeles/?goal=count&goal=segmentation").status_code, 400)
            protected = Browser(HTTP_HOST=self.alpha_domain.domain, enforce_csrf_checks=True)
            protected.cookies = browser.cookies.copy()
            self.assertEqual(protected.post("/modeles/", {"goal": "count"}).status_code, 403)
            knowledge.assert_not_called()
