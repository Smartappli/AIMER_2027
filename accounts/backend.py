"""Rate-limit password verification across the portal, admin and all tenants."""

import logging
from datetime import timedelta

from asgiref.sync import sync_to_async
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_variables
from tenant_users.permissions.backend import UserBackend

from .models import PasswordAttemptWindow, User

ATTEMPT_LIMIT = 10
WINDOW = timedelta(minutes=15)
logger = logging.getLogger("aimer.security.login")


def record_failure(username, event):
    # Correlate attempts in the security log without recording an email or credential.
    principal = salted_hmac("aimer.login", username, algorithm="sha256").hexdigest()[:24]
    logger.warning("password_login.%s account=%s", event, principal)


@transaction.atomic
def reserve_attempt(username):
    # Lock only while reserving a slot. Password hashing happens after commit.
    user_id = (
        User.objects.select_for_update().filter(email=username).values_list("pk", flat=True).first()
    )
    if user_id is None:
        return None
    now = timezone.now()
    window, _ = PasswordAttemptWindow.objects.select_for_update().get_or_create(
        user_id=user_id, defaults={"expires_at": now + WINDOW}
    )
    if window.expires_at <= now:
        window.expires_at = now + WINDOW
        window.attempts = 0
    if window.attempts >= ATTEMPT_LIMIT:
        record_failure(username, "limited")
        raise PermissionDenied
    window.attempts += 1
    window.save(update_fields=["attempts", "expires_at"])
    return window


class PasswordBackend(UserBackend):
    @sensitive_variables("password")
    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = username if username is not None else kwargs.get(User.USERNAME_FIELD)
        if identifier is None or password is None:
            return None
        window = reserve_attempt(identifier)
        user = super().authenticate(request, username=identifier, password=password)
        if user is None:
            record_failure(identifier, "failed")
            # Django stops here, including when a legacy session backend is configured.
            raise PermissionDenied
        if window:
            # A newer reservation must survive completion of an earlier successful check.
            PasswordAttemptWindow.objects.filter(
                pk=window.pk, expires_at=window.expires_at, attempts=window.attempts
            ).update(attempts=0, expires_at=timezone.now())
        return user

    async def aauthenticate(self, request, username=None, password=None, **kwargs):
        return await sync_to_async(self.authenticate)(request, username, password, **kwargs)
