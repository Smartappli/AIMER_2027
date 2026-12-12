from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client as Browser
from django.test import override_settings
from django.utils import timezone
from django.utils.translation import override
from django_tenants.utils import schema_context, schema_exists
from tenant_users.permissions.models import UserTenantPermissions

from accounts.models import User

from . import jobs, storage
from .models import Client, Domain, ImagingJob, TenantActivity
from .tests import TEST_PASSWORD, HospitalFixtures


class HospitalTeamTests(HospitalFixtures):
    clinician: User
    radio: Client
    cardio: Client
    foreign: Client

    def test_dashboard_and_team_forms_have_distinct_localized_titles(self):
        owner = self.login(self.alice, self.alpha_domain.domain)
        for language, dashboard, create, manage in (
            ("fr", "Tableau de bord", "Créer une équipe", "Gérer l’équipe"),
            ("en", "Dashboard", "Create a team", "Manage team"),
        ):
            for path, label in (
                ("/", dashboard),
                ("/equipes/ajouter/", create),
                (f"/equipes/{self.radio.pk}/", f"{manage} · {self.radio.name}"),
            ):
                with self.subTest(path=path, language=language):
                    page = owner.get(path, HTTP_ACCEPT_LANGUAGE=language)
                    self.assertContains(
                        page, f"<title>{label} · {self.alpha.name} · AIMER2027</title>"
                    )

    def test_job_archive_stays_within_the_selected_team(self):
        hospital_job, team_job = ImagingJob.objects.bulk_create(
            [
                ImagingJob(hospital=space, task="count", state="done")
                for space in (self.alpha, self.radio)
            ]
        )
        team = self.login(self.radio.owner, "radiologie.alpha.localhost")
        hospital = self.login(self.alice, self.alpha_domain.domain)
        for owner, visible, hidden in (
            (team, team_job, hospital_job),
            (hospital, hospital_job, team_job),
        ):
            self.assertContains(owner.get("/workshop/jobs/"), str(visible.pk))
            found = owner.get("/workshop/jobs/", {"job": hidden.pk})
            self.assertEqual(list(found.context["page"]), [])

    def test_institution_type_follows_the_parent_and_keeps_teams_isolated(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        owner = self.login(self.alice, self.alpha_domain.domain)
        member = self.login(self.member, "radiologie.alpha.localhost")
        for space in (self.alpha, self.radio, self.beta):
            ImagingJob.objects.create(
                hospital=space,
                task=ImagingJob.Task.COUNT,
                state=ImagingJob.State.RUNNING,
                expires=timezone.now() + timedelta(minutes=5),
            )
        self.assertEqual(owner.get("/").context["running_jobs"], 1)
        self.assertNotContains(
            self.login(self.member, self.alpha_domain.domain).get("/"), "Traitements en cours"
        )
        url = f"/admin/website/client/{self.alpha.pk}/change/"
        self.assertContains(owner.get("/"), "Services cliniques et équipes")
        types = Client.InstitutionType
        self.assertEqual(self.alpha.institution_type, types.HOSPITAL)
        for kind, heading in (
            (types.RESEARCH_CENTER, "Laboratoires et équipes"),
            (types.UNIVERSITY, "Facultés, laboratoires et équipes"),
        ):
            with self.subTest(kind=kind):
                result = admin.post(
                    url,
                    {
                        "name": self.alpha.name,
                        "owner": self.alice.pk,
                        "institution_type": kind,
                        "domains-TOTAL_FORMS": "1",
                        "domains-INITIAL_FORMS": "1",
                        "domains-0-id": self.alpha_domain.pk,
                        "domains-0-tenant": self.alpha.pk,
                        "domains-0-domain": self.alpha_domain.domain,
                        "domains-0-is_primary": "on",
                    },
                )
                self.assertEqual(result.status_code, 302)
                self.assertContains(owner.get("/"), heading)
                self.assertContains(member.get("/"), kind.label)
                self.assertNotContains(member.get("/"), self.beta.name)
                listing = admin.get("/admin/website/client/", {"institution_type": kind})
                self.assertContains(listing, self.radio.name)
                self.assertNotContains(listing, self.foreign.name)
        for lang, translated in (
            ("en", "University"),
            ("fr", "Université"),
            ("nl", "Universiteit"),
            ("de", "Universität"),
        ):
            page = Browser(HTTP_HOST="radiologie.alpha.localhost", HTTP_ACCEPT_LANGUAGE=lang).get(
                "/connexion/"
            )
            self.assertContains(page, translated)
        for obj in (self.radio, Client.objects.get(schema_name="public")):
            page = admin.get(f"/admin/website/client/{obj.pk}/change/")
            self.assertNotIn("institution_type", page.context["adminform"].form.fields)
        self.radio.refresh_from_db()
        self.assertEqual(self.radio.institution_type, "")
        self.assertEqual(self.beta.institution_type, types.HOSPITAL)

    def test_admin_provisions_a_research_center_and_rejects_unknown_types(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        url = "/admin/website/client/add/"
        page = admin.get(url)
        for kind in Client.InstitutionType:
            self.assertContains(page, kind.label)
        data = {"name": "Centre Iris", "slug": "iris", "owner": self.alice.pk}
        invalid = admin.post(url, {**data, "institution_type": "unknown"})
        self.assertTrue(
            invalid.context["adminform"].form.has_error("institution_type", "invalid_choice")
        )
        self.assertEqual(
            admin.post(url, {**data, "institution_type": "research_center"}).status_code, 302
        )
        site = Client.objects.get(schema_name="iris")
        self.assertEqual(site.institution_type, Client.InstitutionType.RESEARCH_CENTER)
        with override("en"):
            self.assertEqual(site.institution_label, "Research center")

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.clinician = User.objects.create_user("clinical@example.test", TEST_PASSWORD)
        cls.alpha.add_user(cls.member)
        for hospital, domain, name, slug, owner in (
            (cls.alpha, cls.alpha_domain, "Imagerie Alpha", "radiologie", cls.member),
            (cls.alpha, cls.alpha_domain, "Cardiologie Alpha", "cardio", cls.alice),
            (cls.beta, cls.beta_domain, "Imagerie Bêta", "radiologie", cls.bob),
        ):
            admin = Browser(HTTP_HOST=domain.domain)
            admin.post("/connexion/", {"username": hospital.owner.email, "password": TEST_PASSWORD})
            response = admin.post(
                "/equipes/ajouter/", {"name": name, "slug": slug, "owner": owner.pk}
            )
            if response.status_code != 302:
                raise AssertionError(f"Team provisioning failed ({response.status_code})")
        Client.deactivate()
        cls.radio = cls.alpha.teams.get(slug="radiologie")
        cls.cardio = cls.alpha.teams.get(slug="cardio")
        cls.foreign = cls.beta.teams.get(slug="radiologie")

    def test_creation_provisions_separate_schemas_domains_and_roles(self):
        self.assertNotEqual(self.radio.schema_name, self.foreign.schema_name)
        for team, domain in (
            (self.radio, "radiologie.alpha.localhost"),
            (self.cardio, "cardio.alpha.localhost"),
            (self.foreign, "radiologie.beta.localhost"),
        ):
            self.assertTrue(schema_exists(team.schema_name))
            self.assertEqual(team.get_primary_domain().domain, domain)
            with schema_context(team.schema_name):
                self.assertEqual(
                    list(UserTenantPermissions.objects.values_list("profile_id", "is_superuser")),
                    [(team.owner_id, True)],
                )
        admin = self.login(self.alice, "alpha.localhost:8000")
        dashboard = admin.get("/")
        self.assertContains(dashboard, 'href="http://radiologie.alpha.localhost:8000/"')
        self.assertContains(dashboard, "cardio.alpha.localhost")
        self.assertNotContains(dashboard, "radiologie.beta.localhost")
        page = self.login(self.member, "alpha.localhost").get("/")
        self.assertContains(page, self.radio.name)
        self.assertNotContains(page, self.cardio.name)
        self.assertNotContains(page, "Créer une équipe")
        self.assertContains(admin.get("/equipes/ajouter/"), "Choisissez un membre actif")
        self.assertContains(admin.get(f"/equipes/{self.radio.pk}/"), self.radio.schema_name)

    def test_activity_journal_attributes_actions_and_separates_hospitals_and_teams(self):
        owner = self.login(self.alice, "alpha.localhost")
        member = self.login(self.member, "alpha.localhost")
        team = self.login(self.member, "radiologie.alpha.localhost")
        other = self.login(self.carol, "gamma.localhost")
        marker = "sensitive-search-marker"
        team.get(f"/?q={marker}")
        rejected = owner.post(f"/workshop/etudes/{uuid4()}/action/", {"action": marker})
        self.assertEqual(rejected.status_code, 404)
        self.assertEqual(owner.generic("NONSTANDARD", "/").status_code, 405)
        owner.get("/workshop/progress/")
        other.get("/")
        self.assertEqual(member.get("/activity/").status_code, 403)
        self.assertEqual(member.post("/deconnexion/").status_code, 302)
        journal = TenantActivity.objects.filter(tenant=self.alpha)
        self.assertTrue(
            journal.filter(
                action="activity", user_id=self.member.pk, status=403, method="GET"
            ).exists()
        )
        self.assertTrue(
            journal.filter(action="login", user_id=self.member.pk, method="POST").exists()
        )
        self.assertTrue(
            journal.filter(action="logout", user_id=self.member.pk, method="POST").exists()
        )
        self.assertFalse(journal.filter(action="progress").exists())
        self.assertTrue(journal.filter(method="OTHER", status=405).exists())
        self.assertTrue(journal.filter(action="study-action", status=404).exists())
        all_events = list(TenantActivity.objects.all().values())
        self.assertNotIn(marker, str(all_events))
        self.assertNotIn(self.member.email, str(all_events))
        for browser, tenant in ((other, self.gamma), (team, self.radio), (owner, self.alpha)):
            response = browser.get("/activity/")
            self.assertEqual(response.status_code, 200)
            rows = list(response.context["page"])
            self.assertTrue(rows)
            self.assertTrue(
                all(row.tenant_id == tenant.pk and row.duration_ms >= 0 for row in rows)
            )

    def test_parent_permissions_validation_and_transfer(self):
        admin = self.login(self.alice, "alpha.localhost")
        member = self.login(self.member, "alpha.localhost")
        team_owner = self.login(self.member, "radiologie.alpha.localhost")
        add = "/equipes/ajouter/"
        edit = f"/equipes/{self.radio.pk}/"
        payload = {"name": "Nouvelle équipe", "slug": "urgences", "owner": self.alice.pk}
        for browser in (team_owner, member):
            self.assertEqual(browser.get(add).status_code, 403)
            self.assertEqual(browser.post(add, payload).status_code, 403)
            self.assertEqual(browser.post(edit, payload).status_code, 403)
        self.assertEqual(admin.post(f"/equipes/{self.foreign.pk}/", payload).status_code, 404)
        with schema_context("public"):
            Domain.objects.create(
                tenant=self.beta, domain="alias.alpha.localhost", is_primary=False
            )
        for slug in ("www", "radiologie", "alias"):
            self.assertContains(admin.post(add, {**payload, "slug": slug}), "indisponible")
        self.assertEqual(admin.post(add, {**payload, "owner": self.bob.pk}).status_code, 200)
        self.assertEqual(self.alpha.teams.count(), 2)
        self.assertEqual(admin.post(edit, payload).status_code, 302)
        self.radio.refresh_from_db()
        self.assertEqual(
            (self.radio.name, self.radio.owner_id, self.radio.slug),
            ("Nouvelle équipe", self.alice.pk, "radiologie"),
        )
        self.assertFalse(self.member.tenants.filter(pk=self.radio.pk).exists())
        self.assertTrue(self.member.tenants.filter(pk=self.alpha.pk).exists())
        self.assertEqual(self.foreign.owner_id, self.bob.pk)

    def test_team_members_and_invitations_are_independent(self):
        owner = self.login(self.member, "radiologie.alpha.localhost")
        owner.post("/membres/ajouter/", {"email": self.clinician.email})
        self.assertEqual(list(self.clinician.tenants.exclude(schema_name="public")), [self.radio])
        page = self.login(self.clinician, "radiologie.alpha.localhost").get("/")
        self.assertContains(page, self.radio.name)
        self.assertNotContains(page, "Ajouter un membre")
        owner.post("/membres/ajouter/", {"email": "new.team@example.test"})
        invite = self.radio.invitations.get(email="new.team@example.test")
        path = f"/invitation/{invite.token}/"
        self.assertEqual(Browser(HTTP_HOST="cardio.alpha.localhost").get(path).status_code, 404)
        self.assertContains(Browser(HTTP_HOST="radiologie.alpha.localhost").get(path), invite.email)
        sibling = self.login(self.alice, "cardio.alpha.localhost")
        self.assertEqual(sibling.post(f"/membres/{self.clinician.pk}/retirer/").status_code, 404)
        self.assertEqual(owner.post(f"/membres/{self.clinician.pk}/retirer/").status_code, 302)
        self.assertFalse(self.clinician.tenants.filter(pk=self.radio.pk).exists())

    @override_settings(WORKER_TOKENS={"alpha": "alpha-test", "beta": "beta-test"})
    def test_hospital_worker_processes_child_upload_and_progress_is_private(self):
        owner = self.login(self.member, "radiologie.alpha.localhost")
        sibling = self.login(self.alice, "cardio.alpha.localhost")
        parent = self.login(self.alice, "alpha.localhost")
        other = self.login(self.bob, "radiologie.beta.localhost")
        with patch.object(storage, "client") as s3, patch.object(jobs, "client", s3):
            s3.return_value.generate_presigned_url.return_value = "https://objects.example.test/job"
            self.assertEqual(
                owner.post(
                    "/workshop/",
                    {"task": "count", "images": SimpleUploadedFile("slice.png", b"sample")},
                ).status_code,
                302,
            )
            job = ImagingJob.objects.get(hospital=self.radio)
            self.assertIn(f"hospitals/{self.radio.pk}/", job.inputs[0]["image"]["key"])
            self.assertIsNone(self.worker_call("beta.localhost", "beta-test").json()["job"])
            self.assertEqual(self.worker_call("alpha.localhost", "beta-test").status_code, 403)
            claimed = self.worker_call("alpha.localhost", "alpha-test").json()["job"]
            self.assertEqual(claimed["id"], str(job.pk))
            report = {"lease": claimed["lease"], "action": "progress", "completed": 1, "total": 2}
            self.assertEqual(
                self.worker_call("beta.localhost", "beta-test", job.pk, report).status_code, 409
            )
            self.assertEqual(
                self.worker_call("alpha.localhost", "alpha-test", job.pk, report).status_code, 200
            )
            self.assertContains(owner.get("/workshop/"), '<progress aria-label=')
            self.assertEqual(owner.get("/workshop/progress/").json()["jobs"][0]["completed"], 1)
            for browser in (sibling, parent, other):
                self.assertEqual(browser.get("/workshop/progress/").json()["jobs"], [])
            report["completed"] = 2
            self.worker_call("alpha.localhost", "alpha-test", job.pk, report)
            self.worker_call("alpha.localhost", "alpha-test", job.pk, {**report, "action": "done"})
            url = owner.get("/workshop/progress/").json()["jobs"][0]["download"]
            self.assertTrue(url)
            for browser in (sibling, parent, other):
                self.assertEqual(browser.get(url).status_code, 404)

    def worker_call(self, host, token, pk=None, data=None):
        path = f"/api/v1/jobs/{pk}/" if pk else "/api/v1/jobs/claim/"
        return Browser(HTTP_HOST=host).post(
            path, data or {}, content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def test_team_federation_uses_only_its_dedicated_worker(self):
        owner = self.login(self.member, "radiologie.alpha.localhost")
        with override_settings(WORKER_TOKENS={"alpha": "alpha-test"}):
            unavailable = owner.get("/workshop/?task=federated")
            self.assertNotContains(unavailable, 'href="?task=federated#launch"')
            self.assertNotContains(unavailable, 'href="?task=train_counter#launch"')
            self.assertContains(unavailable, 'name="task" value="segment"')
            self.assertEqual(owner.post("/workshop/", {"task": "federated"}).status_code, 400)
        with (
            override_settings(
                WORKER_TOKENS={
                    "alpha": "alpha-test",
                    self.radio.schema_name: "radio-test",
                    self.cardio.schema_name: "cardio-test",
                }
            ),
            patch.object(storage, "client"),
        ):
            self.assertEqual(owner.post("/workshop/", {"task": "federated"}).status_code, 302)
            self.assertIsNone(self.worker_call("alpha.localhost", "alpha-test").json()["job"])
            self.assertIsNone(
                self.worker_call("cardio.alpha.localhost", "cardio-test").json()["job"]
            )
            self.assertEqual(
                self.worker_call("radiologie.alpha.localhost", "alpha-test").status_code, 403
            )
            assigned = self.worker_call("radiologie.alpha.localhost", "radio-test").json()["job"]
            self.assertEqual(assigned["task"], "federated")
            state = {"lease": assigned["lease"], "action": "heartbeat"}
            self.assertEqual(
                self.worker_call(
                    "alpha.localhost", "alpha-test", assigned["id"], state
                ).status_code,
                409,
            )
            self.assertEqual(
                self.worker_call(
                    "radiologie.alpha.localhost", "radio-test", assigned["id"], state
                ).status_code,
                200,
            )
