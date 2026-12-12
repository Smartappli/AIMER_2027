from django.test import Client as Browser

from .models import PresenterPreference
from .tests import HospitalFixtures


class ScientificPresenterTests(HospitalFixtures):
    def test_mask_agreement_explanations_are_localized(self):
        browser = self.login(self.alice, "alpha.localhost")
        for language, explanation in (
            ("en", "The marked regions overlap in part."),
            ("fr", "Les régions tracées se recouvrent en partie."),
            ("nl", "De gemarkeerde gebieden overlappen elkaar gedeeltelijk."),
            ("de", "Die markierten Bereiche überlappen sich teilweise."),
        ):
            browser.post("/language/", {"language": language})
            page = browser.get("/workshop/annotate/")
            self.assertContains(page, f'data-partial="{explanation}"')

    def test_annotation_requires_membership_of_the_current_workspace(self):
        url = "/workshop/annotate/"
        self.assertEqual(Browser(HTTP_HOST="alpha.localhost").get(url).status_code, 302)
        alpha = self.login(self.alice, "alpha.localhost")
        self.assertContains(alpha.get(url), 'id="region-accept"')
        self.assertEqual(alpha.post(url).status_code, 405)
        alpha.defaults["HTTP_HOST"] = "beta.localhost"
        self.assertIn(alpha.get(url).status_code, (302, 403))

    def test_choice_is_per_user_and_workspace_across_three_hospitals(self):
        for site in (self.beta, self.gamma):
            site.add_user(self.alice)
        choices = ((self.alpha, "lin"), (self.beta, "malik"), (self.gamma, "none"))
        for site, avatar in choices:
            browser = self.login(self.alice, site.get_primary_domain().domain)
            self.assertContains(browser.get("/modeles/"), 'data-current="nora"')
            self.assertEqual(browser.get("/modeles/presenter/").status_code, 405)
            response = browser.post("/modeles/presenter/", {"avatar": avatar, "tenant": "other"})
            self.assertRedirects(response, "/modeles/", fetch_redirect_response=False)
        for site, avatar in choices:
            browser = self.login(self.alice, site.get_primary_domain().domain)
            self.assertContains(browser.get("/modeles/"), f'data-current="{avatar}"')
            self.assertNotContains(browser.get("/"), 'id="presenter"')
        beta = self.login(self.bob, self.beta_domain.domain)
        self.assertContains(beta.get("/modeles/"), 'data-current="nora"')
        self.assertEqual(beta.post("/modeles/presenter/", {"avatar": "unknown"}).status_code, 400)
        self.assertEqual(
            beta.post(
                "/modeles/presenter/", {"avatar": "lin"}, HTTP_ACCEPT="application/json"
            ).json(),
            {"avatar": "lin"},
        )
        self.assertEqual(PresenterPreference.objects.count(), 4)
        self.assertEqual(
            Browser(HTTP_HOST=self.alpha_domain.domain)
            .post("/modeles/presenter/", {"avatar": "lin"})
            .status_code,
            302,
        )
