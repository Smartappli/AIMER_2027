import os
from datetime import timedelta
from queue import Queue
from unittest.mock import patch
from urllib.parse import urlsplit

from celery.contrib.testing.worker import start_worker
from django.core import mail
from django.db import IntegrityError, connection, transaction
from django.test import Client as Browser
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from django_tenants.utils import schema_context, tenant_context
from tenant_users.permissions.models import UserTenantPermissions
from tenant_users.tenants.tasks import provision_tenant
from tenant_users.tenants.utils import create_public_tenant

from accounts.models import User
from AIMER2027 import celery_app

from .models import Client, Domain, MembershipInvitation
from .views import create_invited_account

TEST_PASSWORD = "a-password-only-for-these-tests"


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class HospitalFixtures(TestCase):
    operator: User
    alice: User
    bob: User
    carol: User
    member: User
    alpha: Client
    beta: Client
    gamma: Client
    alpha_domain: Domain
    beta_domain: Domain
    gamma_domain: Domain

    @classmethod
    def setUpTestData(cls):
        _, _, cls.operator = create_public_tenant(
            "localhost",
            "central@example.test",
            is_staff=True,
            is_superuser=True,
            owner_extra_data={"password": TEST_PASSWORD},
        )
        cls.alice = User.objects.create_user("alice@example.test", TEST_PASSWORD)
        cls.bob = User.objects.create_user("bob@example.test", TEST_PASSWORD)
        cls.carol = User.objects.create_user("carol@example.test", TEST_PASSWORD)
        cls.member = User.objects.create_user("member@example.test", TEST_PASSWORD)
        cls.alpha, cls.alpha_domain = provision_tenant(
            "Workshop Alpha", "alpha", cls.alice, schema_name="alpha"
        )
        cls.beta, cls.beta_domain = provision_tenant(
            "Studio Bêta", "beta", cls.bob, schema_name="beta"
        )
        cls.gamma, cls.gamma_domain = provision_tenant(
            "Hôpital Gamma", "gamma", cls.carol, schema_name="gamma"
        )

    def setUp(self):
        Client.deactivate()
        self.addCleanup(Client.deactivate)

    def login(self, user, host, path="/connexion/"):
        browser = Browser(HTTP_HOST=host)
        response = browser.post(path, {"username": user.email, "password": TEST_PASSWORD})
        self.assertEqual(response.status_code, 302)
        return browser


class TenantInterfaceTests(HospitalFixtures):
    def test_tenant_pages_redirects_and_errors_disallow_cache_storage(self):
        guest = Browser(HTTP_HOST=self.alpha_domain.domain)
        self.alpha.add_user(self.member)
        member = self.login(self.member, self.alpha_domain.domain)
        dashboard = member.get("/")
        self.assertIn("Cookie", dashboard["Vary"].split(", "))
        for response, status in (
            (dashboard, 200),
            (guest.get("/"), 302),
            (member.get("/activity/"), 403),
            (member.get("/missing/"), 404),
        ):
            with self.subTest(status=status):
                self.assertEqual(response.status_code, status)
                self.assertLessEqual(
                    {"private", "no-store"}, set(response["Cache-Control"].split(", "))
                )
        with override_settings(SECURE_SSL_REDIRECT=True):
            https_redirect = Browser(HTTP_HOST=self.alpha_domain.domain).get("/")
        self.assertEqual(https_redirect.status_code, 301)
        self.assertIn("no-store", https_redirect["Cache-Control"].split(", "))

    def test_central_redirect_cache_depends_on_credentials(self):
        public = Browser(HTTP_HOST="localhost")
        anonymous = public.get("/")
        self.assertRedirects(anonymous, "/admin/", fetch_redirect_response=False)
        self.assertNotIn("no-store", anonymous.get("Cache-Control", ""))
        admin = self.login(self.operator, "localhost", "/admin/login/")
        for response in (public.get("/", HTTP_AUTHORIZATION="Bearer synthetic"), admin.get("/")):
            self.assertRedirects(response, "/admin/", fetch_redirect_response=False)
            self.assertIn("no-store", response["Cache-Control"].split(", "))

    def test_browser_policy_on_public_admin_and_tenant_editor(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        portal = self.login(self.alice, self.alpha_domain.domain)
        expected = {
            "base-uri 'none'",
            "form-action 'self'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "script-src 'self'",
            "worker-src 'self'",
        }
        for browser, path in (
            (admin, "/admin/website/client/add/"),
            (portal, "/workshop/annotate/"),
        ):
            with self.subTest(path=path):
                response = browser.get(path)
                self.assertEqual(response.status_code, 200)
                directives = response.headers["Content-Security-Policy"].split(";")
                self.assertEqual({value.strip() for value in directives}, expected)

    def test_public_admin_creates_an_account_and_a_routable_tenant(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        self.assertEqual(admin.get("/admin/website/client/add/").status_code, 200)
        response = admin.post(
            "/admin/accounts/user/add/",
            {
                "email": "new@example.test",
                "usable_password": "true",
                "password1": TEST_PASSWORD,
                "password2": TEST_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)
        owner = User.objects.get(email="new@example.test")
        self.assertTrue(owner.check_password(TEST_PASSWORD))
        self.assertTrue(owner.tenants.filter(schema_name="public").exists())

        data = {"name": "Bureau Nord", "slug": "bureau-nord", "owner": owner.pk, "on_trial": "on"}
        self.assertEqual(admin.post("/admin/website/client/add/", data).status_code, 302)
        tenant = Client.objects.get(schema_name="bureau_nord")
        host = "bureau-nord.localhost"
        self.assertEqual(tenant.get_primary_domain().domain, host)
        browser = self.login(owner, host)
        self.assertContains(browser.get("/"), "Bureau Nord")
        self.assertTrue(owner.tenants.filter(pk=tenant.pk).exists())
        self.assertContains(admin.post("/admin/website/client/add/", data), "déjà utilisé")
        self.assertEqual(Domain.objects.filter(tenant=tenant).count(), 1)

    def test_admin_edits_the_primary_domain_and_transfers_ownership(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        url = f"/admin/website/client/{self.alpha.pk}/change/"
        data = {
            "name": self.alpha.name,
            "owner": self.bob.pk,
            "paid_until": "",
            "domains-TOTAL_FORMS": "1",
            "domains-INITIAL_FORMS": "1",
            "domains-0-id": self.alpha_domain.pk,
            "domains-0-tenant": self.alpha.pk,
            "domains-0-domain": "studio-alpha.localhost",
            "domains-0-is_primary": "on",
        }
        invalid = {**data, "domains-0-is_primary": ""}
        self.assertContains(admin.post(url, invalid), "exactement un domaine principal")
        self.alpha.refresh_from_db()
        self.assertEqual(self.alpha.owner_id, self.alice.pk)
        self.assertEqual(admin.post(url, data).status_code, 302)
        self.alpha.refresh_from_db()
        self.assertEqual(self.alpha.owner_id, self.bob.pk)
        self.assertFalse(self.alice.tenants.filter(pk=self.alpha.pk).exists())
        self.assertEqual(Browser(HTTP_HOST="alpha.localhost").get("/connexion/").status_code, 404)
        browser = self.login(self.bob, "studio-alpha.localhost")
        self.assertContains(browser.get("/"), "Ajouter un membre")

    def test_admin_cannot_reassign_another_tenants_domain(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        response = admin.post(
            f"/admin/website/client/{self.alpha.pk}/change/",
            {
                "name": self.alpha.name,
                "owner": self.alice.pk,
                "domains-TOTAL_FORMS": "1",
                "domains-INITIAL_FORMS": "1",
                "domains-0-id": self.alpha_domain.pk,
                "domains-0-tenant": self.alpha.pk,
                "domains-0-domain": "WWW.BETA.LOCALHOST.",
                "domains-0-is_primary": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        domain_form = response.context["inline_admin_formsets"][0].formset.forms[0]
        self.assertTrue(domain_form.has_error("domain", "unique"))
        for tenant, host in ((self.alpha, "alpha.localhost"), (self.beta, "beta.localhost")):
            with self.subTest(host=host):
                self.assertEqual(tenant.get_primary_domain().domain, host)
                page = Browser(HTTP_HOST=host).get("/connexion/")
                self.assertContains(page, tenant.name)

    def test_admin_lists_primary_domains_and_keeps_public_ownership_readonly(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        listing = admin.get("/admin/website/client/")
        for domain in (self.alpha_domain, self.beta_domain, self.gamma_domain):
            self.assertContains(listing, domain.domain)

        public = Client.objects.get(schema_name="public")
        page = admin.get(f"/admin/website/client/{public.pk}/change/")
        self.assertEqual(page.status_code, 200)
        form = page.context["adminform"].form
        self.assertNotIn("owner", form.fields)
        self.assertNotIn("slug", form.fields)

    def test_admin_cannot_provision_a_subdomain_used_as_an_alias(self):
        alias = Domain.objects.create(tenant=self.beta, domain="bureau.localhost", is_primary=False)
        admin = self.login(self.operator, "localhost", "/admin/login/")
        page = admin.post(
            "/admin/website/client/add/",
            {"name": "Bureau", "slug": "bureau", "owner": self.alice.pk},
        )
        self.assertContains(page, "Ce sous-domaine est déjà attribué.")
        self.assertFalse(Client.objects.filter(schema_name="bureau").exists())
        self.assertEqual(Domain.objects.get(domain=alias.domain).tenant_id, self.beta.pk)

    def test_editing_trial_status_preserves_ownership_and_the_other_tenant(self):
        admin = self.login(self.operator, "localhost", "/admin/login/")
        url = f"/admin/website/client/{self.alpha.pk}/change/"
        page = admin.post(
            url,
            {
                "name": "Workshop Horizon",
                "on_trial": "on",
                "owner": self.alice.pk,
                "domains-TOTAL_FORMS": "1",
                "domains-INITIAL_FORMS": "1",
                "domains-0-id": self.alpha_domain.pk,
                "domains-0-tenant": self.alpha.pk,
                "domains-0-domain": self.alpha_domain.domain,
                "domains-0-is_primary": "on",
            },
        )
        self.assertEqual(page.status_code, 302)
        self.alpha.refresh_from_db()
        self.beta.refresh_from_db()
        self.assertEqual(self.alpha.name, "Workshop Horizon")
        self.assertTrue(self.alpha.on_trial)
        self.assertEqual(self.alpha.owner_id, self.alice.pk)
        self.assertEqual(self.beta.name, "Studio Bêta")
        self.assertEqual(self.beta.owner_id, self.bob.pk)

    def test_each_host_has_its_own_dashboard_and_login(self):
        public = Browser(HTTP_HOST="localhost")
        self.assertRedirects(public.get("/"), "/admin/", fetch_redirect_response=False)
        for owner, tenant, domain in (
            (self.alice, self.alpha, self.alpha_domain),
            (self.bob, self.beta, self.beta_domain),
            (self.carol, self.gamma, self.gamma_domain),
        ):
            with self.subTest(host=domain.domain):
                guest = Browser(HTTP_HOST=domain.domain)
                self.assertRedirects(
                    guest.get("/"), "/connexion/?next=/", fetch_redirect_response=False
                )
                self.assertContains(guest.get("/connexion/"), tenant.name)
                browser = self.login(owner, domain.domain)
                page = browser.get("/")
                self.assertContains(page, tenant.name)
                self.assertEqual(page.wsgi_request.tenant.pk, tenant.pk)
                self.assertEqual(browser.get("/admin/website/client/").status_code, 404)
                self.assertEqual(browser.post("/deconnexion/").status_code, 302)
                self.assertEqual(browser.get("/").status_code, 302)
        self.assertEqual(Browser(HTTP_HOST="inconnu.localhost").get("/").status_code, 404)
        guest = Browser(HTTP_HOST="beta.localhost")
        response = guest.post(
            "/connexion/", {"username": self.alice.email, "password": TEST_PASSWORD}
        )
        self.assertContains(response, "Connexion impossible")
        self.assertEqual(guest.get("/").status_code, 302)

    def test_owner_manages_only_membership_of_the_current_tenant(self):
        self.beta.add_user(self.member)
        owner = self.login(self.alice, "alpha.localhost")
        self.assertEqual(
            owner.post("/membres/ajouter/", {"email": self.member.email}).status_code, 302
        )
        self.assertContains(owner.get("/"), self.member.email)
        self.assertContains(
            owner.post("/membres/ajouter/", {"email": self.member.email}), "déjà membre"
        )
        member = self.login(self.member, "alpha.localhost")
        self.assertNotContains(member.get("/"), "Ajouter un membre")
        self.assertEqual(
            member.post("/membres/ajouter/", {"email": self.bob.email}).status_code, 403
        )
        self.assertEqual(member.post(f"/membres/{self.alice.pk}/retirer/").status_code, 403)
        self.assertEqual(owner.post(f"/membres/{self.alice.pk}/retirer/").status_code, 403)
        self.assertEqual(owner.post(f"/membres/{self.bob.pk}/retirer/").status_code, 404)
        self.assertEqual(owner.post(f"/membres/{self.member.pk}/retirer/").status_code, 302)
        self.assertEqual(member.get("/").status_code, 404)
        beta = self.login(self.member, "beta.localhost")
        self.assertContains(beta.get("/"), self.beta.name)
        with tenant_context(self.alpha):
            self.assertFalse(UserTenantPermissions.objects.filter(profile=self.member).exists())
        with tenant_context(self.beta):
            self.assertTrue(UserTenantPermissions.objects.filter(profile=self.member).exists())

    def test_shared_user_can_manage_members_only_where_they_are_owner(self):
        self.beta.add_user(self.alice)
        alpha = self.login(self.alice, self.alpha_domain.domain)
        beta = self.login(self.alice, self.beta_domain.domain)
        self.assertContains(alpha.get("/"), "Ajouter un membre")
        self.assertNotContains(beta.get("/"), "Ajouter un membre")

        data = {"email": self.member.email}
        self.assertEqual(beta.post("/membres/ajouter/", data).status_code, 403)
        self.assertRedirects(
            alpha.post("/membres/ajouter/", data), "/", fetch_redirect_response=False
        )
        self.assertTrue(self.member.tenants.filter(pk=self.alpha.pk).exists())
        self.assertFalse(self.member.tenants.filter(pk=self.beta.pk).exists())
        gamma = Browser(HTTP_HOST=self.gamma_domain.domain)
        self.assertContains(
            gamma.post("/connexion/", {"username": self.alice.email, "password": TEST_PASSWORD}),
            "Connexion impossible",
        )
        self.assertFalse(self.member.tenants.filter(pk=self.gamma.pk).exists())

    def test_admin_disabling_a_shared_account_revokes_access_on_all_three_hosts(self):
        self.alpha.add_user(self.member)
        self.beta.add_user(self.member)
        self.gamma.add_user(self.member)
        sessions = [
            (domain, self.login(self.member, domain.domain))
            for domain in (self.alpha_domain, self.beta_domain, self.gamma_domain)
        ]
        for domain, browser in sessions:
            self.assertContains(browser.get("/"), domain.tenant.name)

        admin = self.login(self.operator, "localhost", "/admin/login/")
        url = f"/admin/accounts/user/{self.member.pk}/change/"
        self.assertEqual(admin.post(url, {"email": self.member.email}).status_code, 302)
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_active)
        for domain, browser in sessions:
            with self.subTest(host=domain.domain):
                self.assertRedirects(
                    browser.get("/"), "/connexion/?next=/", fetch_redirect_response=False
                )

        self.assertEqual(
            admin.post(url, {"email": self.member.email, "is_active": "on"}).status_code, 302
        )
        for domain, _ in sessions:
            with self.subTest(reactivated=domain.domain):
                browser = self.login(self.member, domain.domain)
                self.assertContains(browser.get("/"), domain.tenant.name)

    def test_owner_cannot_add_an_invalid_address_or_a_disabled_account(self):
        self.beta.add_user(self.member)
        User.objects.filter(pk=self.member.pk).update(is_active=False)
        owner = self.login(self.alice, self.alpha_domain.domain)
        for email in ("invalid-address", self.member.email):
            with self.subTest(email=email):
                page = owner.post("/membres/ajouter/", {"email": email})
                self.assertEqual(page.status_code, 200)
                self.assertTrue(page.context["member_form"].has_error("email"))
                self.assertFalse(self.alpha.invitations.filter(email=email).exists())
        self.assertFalse(self.member.tenants.filter(pk=self.alpha.pk).exists())
        self.assertTrue(self.member.tenants.filter(pk=self.beta.pk).exists())

    def test_language_switch_after_rejected_membership_returns_to_the_form(self):
        owner = self.login(self.alice, self.alpha_domain.domain)
        members = (
            User.objects.filter(tenants=self.alpha).order_by("pk").values_list("pk", flat=True)
        )
        members_before = list(members)
        with self.captureOnCommitCallbacks(execute=True):
            rejected = owner.post("/membres/ajouter/", {"email": "invalid-address"})
            self.assertTrue(rejected.context["member_form"].has_error("email"))
            next_url = rejected.context["language_next"]
            self.assertEqual(next_url, "/#add-title")
            self.assertContains(rejected, f'<input type="hidden" name="next" value="{next_url}">')
            translated = owner.post("/language/", {"language": "en", "next": next_url}, follow=True)
        self.assertEqual(translated.redirect_chain, [(next_url, 302)])
        self.assertContains(translated, '<h2 id="add-title" tabindex="-1">Add a member</h2>')
        self.assertEqual(members_before, list(members.all()))
        self.assertFalse(self.alpha.invitations.exists())
        self.assertEqual(len(mail.outbox), 0)

    def invite(self, owner, host, email):
        browser = self.login(owner, host)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(browser.post("/membres/ajouter/", {"email": email}).status_code, 302)
        message = mail.outbox[-1]
        self.assertEqual(message.to, [email])
        link = urlsplit(message.body.splitlines()[-1])
        self.assertEqual(link.hostname, host)
        return link.path

    def test_invited_member_chooses_one_password_for_three_tenants(self):
        email = "invitee@example.test"
        alpha_link = self.invite(self.alice, "alpha.localhost", email)
        beta_link = self.invite(self.bob, "beta.localhost", email)
        gamma_link = self.invite(self.carol, "gamma.localhost", email)
        alpha = Browser(HTTP_HOST="alpha.localhost")
        beta = Browser(HTTP_HOST="beta.localhost")
        self.assertEqual(beta.get(alpha_link).status_code, 404)
        self.assertContains(alpha.get(alpha_link), "new_password1")
        self.assertFalse(User.objects.filter(email=email).exists())
        passwords = {"new_password1": TEST_PASSWORD, "new_password2": TEST_PASSWORD}
        self.assertEqual(alpha.post(alpha_link, passwords).status_code, 302)
        self.assertEqual(alpha.get(alpha_link).status_code, 404)
        self.assertNotContains(beta.get(beta_link), "new_password1")
        self.assertEqual(beta.post(beta_link).status_code, 302)
        gamma = Browser(HTTP_HOST="gamma.localhost")
        self.assertNotContains(gamma.get(gamma_link), "new_password1")
        self.assertEqual(gamma.post(gamma_link).status_code, 302)
        member = User.objects.get(email=email)
        for host in ("alpha.localhost", "beta.localhost", "gamma.localhost"):
            self.assertContains(self.login(member, host).get("/"), "Membre")

    def test_pending_invitation_rechecks_account_status_and_membership(self):
        email = "returning@example.test"
        link = self.invite(self.alice, self.alpha_domain.domain, email)
        self.invite(self.bob, self.beta_domain.domain, email)
        Client.deactivate()
        member = User.objects.create_user(email, TEST_PASSWORD)
        User.objects.filter(pk=member.pk).update(is_active=False)
        guest = Browser(HTTP_HOST=self.alpha_domain.domain)
        self.assertEqual(guest.post(link).status_code, 403)
        self.assertTrue(self.alpha.invitations.filter(email=email).exists())
        self.assertFalse(member.tenants.filter(pk=self.alpha.pk).exists())

        User.objects.filter(pk=member.pk).update(is_active=True)
        self.alpha.add_user(member)
        self.assertRedirects(guest.post(link), "/connexion/", fetch_redirect_response=False)
        self.assertFalse(self.alpha.invitations.filter(email=email).exists())
        self.assertTrue(self.beta.invitations.filter(email=email).exists())
        self.assertEqual(member.tenants.filter(pk=self.alpha.pk).count(), 1)
        self.assertFalse(member.tenants.filter(pk=self.beta.pk).exists())

    def test_account_created_by_another_invitation_keeps_its_password(self):
        with tenant_context(self.beta):
            existing = create_invited_account(self.alice.email, "another-registration-password")
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_schema()")
                self.assertEqual(cursor.fetchone()[0], self.beta.schema_name)
        self.assertEqual(existing.pk, self.alice.pk)
        self.assertTrue(existing.check_password(TEST_PASSWORD))
        self.assertFalse(existing.tenants.filter(pk=self.beta.pk).exists())

    def test_account_creation_propagates_an_unrelated_database_error(self):
        email = "unregistered@example.test"
        error = IntegrityError("account creation failed")
        with patch.object(User.objects, "create_user", side_effect=error):
            with self.assertRaises(IntegrityError) as raised:
                create_invited_account(email, TEST_PASSWORD)
        self.assertIs(raised.exception, error)
        self.assertFalse(User.objects.filter(email=email).exists())

    def test_invitation_can_be_resent_cancelled_and_expire(self):
        email = "pending@example.test"
        old_link = self.invite(self.alice, "alpha.localhost", email)
        link = self.invite(self.alice, "alpha.localhost", email)
        browser = self.login(self.alice, "alpha.localhost")
        self.assertEqual(browser.get(old_link).status_code, 404)
        invitation = MembershipInvitation.objects.get(tenant=self.alpha, email=email)
        self.assertContains(browser.get("/"), "Invitations en attente")
        self.assertEqual(
            self.login(self.bob, "beta.localhost")
            .post(f"/invitations/{invitation.pk}/annuler/")
            .status_code,
            404,
        )
        self.assertEqual(browser.post(f"/invitations/{invitation.pk}/annuler/").status_code, 302)
        self.assertEqual(browser.get(link).status_code, 404)
        link = self.invite(self.alice, "alpha.localhost", email)
        MembershipInvitation.objects.filter(tenant=self.alpha, email=email).update(
            sent_at=timezone.now() - timedelta(days=8)
        )
        self.assertEqual(browser.get(link).status_code, 404)
        self.assertFalse(User.objects.filter(email=email).exists())

    def test_rolling_back_an_invitation_sends_no_email(self):
        email = "pending@example.test"
        beta_link = self.invite(self.bob, self.beta_domain.domain, email)
        alpha = self.login(self.alice, self.alpha_domain.domain)
        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                response = alpha.post("/membres/ajouter/", {"email": email})
                self.assertRedirects(response, "/", fetch_redirect_response=False)
                self.assertTrue(self.alpha.invitations.filter(email=email).exists())
                transaction.set_rollback(True)

        self.assertFalse(self.alpha.invitations.filter(email=email).exists())
        self.assertEqual(len(mail.outbox), 1)
        beta = Browser(HTTP_HOST=self.beta_domain.domain)
        self.assertEqual(beta.get(beta_link).status_code, 200)

    def test_invitation_can_be_delivered_after_a_mail_failure(self):
        email = "retry@example.test"
        alpha = self.login(self.alice, self.alpha_domain.domain)
        with (
            patch("website.views.EmailMessage.send", side_effect=OSError("mail offline")) as send,
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = alpha.post("/membres/ajouter/", {"email": email})
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        send.assert_called_once()
        invitation = self.alpha.invitations.get(email=email)
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(User.objects.filter(email=email).exists())

        link = self.invite(self.alice, self.alpha_domain.domain, email)
        invitation.refresh_from_db()
        self.assertEqual(link, f"/invitation/{invitation.token}/")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(Browser(HTTP_HOST=self.alpha_domain.domain).get(link).status_code, 200)

    def test_invalid_password_confirmation_leaves_the_invitation_usable(self):
        email = "new-member@example.test"
        link = self.invite(self.alice, self.alpha_domain.domain, email)
        alpha = Browser(HTTP_HOST=self.alpha_domain.domain)
        invitation = alpha.get(link)
        for field in ("new_password1", "new_password2"):
            help_id = f"id_{field}_helptext"
            self.assertContains(invitation, f'aria-describedby="{help_id}"')
            self.assertContains(invitation, f'id="{help_id}"', count=1)
        response = alpha.post(link, {"new_password1": TEST_PASSWORD, "new_password2": "mismatch"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("new_password2", "password_mismatch"))
        self.assertContains(response, 'id="id_new_password2_helptext"', count=1)
        self.assertContains(response, 'id="id_new_password2_error"', count=1)
        self.assertFalse(User.objects.filter(email=email).exists())
        self.assertTrue(self.alpha.invitations.filter(email=email).exists())

        response = alpha.post(
            link, {"new_password1": TEST_PASSWORD, "new_password2": TEST_PASSWORD}
        )
        self.assertRedirects(response, "/connexion/", fetch_redirect_response=False)
        member = User.objects.get(email=email)
        self.assertTrue(member.tenants.filter(pk=self.alpha.pk).exists())
        self.assertFalse(member.tenants.filter(pk=self.beta.pk).exists())
        self.assertFalse(self.alpha.invitations.filter(email=email).exists())


worker_observations: Queue[tuple[str, list[str]]] = Queue()


@celery_app.task(ignore_result=True)
def inspect_tenant_in_worker():
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_schema()")
        schema = cursor.fetchone()[0]
    emails = list(
        UserTenantPermissions.objects.order_by("profile__email").values_list(
            "profile__email", flat=True
        )
    )
    worker_observations.put((schema, emails))


class TenantWorkerTests(TransactionTestCase):
    @patch.dict(os.environ, {"CELERY_BROKER_URL": "memory://"})
    def test_worker_processes_alternating_schemas(self):
        public, _, owner = create_public_tenant("localhost", "worker-a@example.test")
        other = User.objects.create_user("worker-b@example.test")
        third = User.objects.create_user("worker-c@example.test")
        alpha, _ = provision_tenant("Alpha", "alpha", owner, schema_name="worker_alpha")
        self.addCleanup(alpha.delete, force_drop=True)
        beta, _ = provision_tenant("Bêta", "beta", other, schema_name="worker_beta")
        self.addCleanup(beta.delete, force_drop=True)
        gamma, _ = provision_tenant("Gamma", "gamma", third, schema_name="worker_gamma")
        self.addCleanup(gamma.delete, force_drop=True)
        self.addCleanup(Client.deactivate)
        with start_worker(celery_app, pool="solo", perform_ping_check=False):
            for tenant, emails in (
                (alpha, [owner.email]),
                (beta, [other.email]),
                (gamma, [third.email]),
                (public, [owner.email, other.email, third.email]),
            ):
                with schema_context(tenant.schema_name):
                    inspect_tenant_in_worker.delay()
                self.assertEqual(worker_observations.get(timeout=15), (tenant.schema_name, emails))
