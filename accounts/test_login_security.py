from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.contrib.auth import aauthenticate, authenticate
from django.test import Client
from django.utils import timezone

from website.tests import TEST_PASSWORD, HospitalFixtures

from .models import PasswordAttemptWindow


class LoginSecurityTests(HospitalFixtures):
    @patch("accounts.backend.ATTEMPT_LIMIT", 2)
    def test_tenant_and_admin_share_the_limit_and_the_account_recovers(self):
        portal = Client(headers={"host": "alpha.localhost"})
        admin = Client(headers={"host": "localhost"})
        username = self.operator.email
        wrong = {"username": username, "password": "synthetic-wrong-password"}
        valid = {"username": username, "password": TEST_PASSWORD}
        with self.assertLogs("aimer.security.login", "WARNING") as events:
            portal.post("/connexion/", wrong)
            admin.post("/admin/login/", wrong)
            self.assertEqual(admin.post("/admin/login/", valid).status_code, 200)
        self.assertNotIn("_auth_user_id", admin.session)
        messages = " ".join(events.output)
        self.assertIn("password_login.limited", messages)
        for value in (username, wrong["password"], TEST_PASSWORD):
            self.assertNotIn(value, messages)
        self.assertEqual(PasswordAttemptWindow.objects.get(pk=self.operator.pk).attempts, 2)
        self.assertIsNotNone(authenticate(username=self.bob.email, password=TEST_PASSWORD))
        PasswordAttemptWindow.objects.filter(pk=self.operator.pk).update(expires_at=timezone.now())
        self.assertEqual(admin.post("/admin/login/", valid).status_code, 302)
        self.assertEqual(PasswordAttemptWindow.objects.get(pk=self.operator.pk).attempts, 0)

    @patch("accounts.backend.ATTEMPT_LIMIT", 1)
    def test_async_authentication_respects_reservations_and_unknown_names_create_no_rows(self):
        with self.assertLogs("aimer.security.login"):
            self.assertIsNone(authenticate(username="absent@example.test", password="wrong"))
            self.assertFalse(PasswordAttemptWindow.objects.exists())
            self.assertIsNone(
                async_to_sync(aauthenticate)(username=self.bob.email, password="wrong")
            )
            self.assertIsNone(
                async_to_sync(aauthenticate)(username=self.bob.email, password=TEST_PASSWORD)
            )
