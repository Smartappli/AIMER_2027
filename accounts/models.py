from django.db import models
from tenant_users.tenants.models import UserProfile


class User(UserProfile):
    """Identité partagée entre les locataires auxquels le compte appartient."""

    class Meta:
        verbose_name = "compte"
        verbose_name_plural = "comptes"


class PasswordAttemptWindow(models.Model):
    user = models.OneToOneField(User, primary_key=True, on_delete=models.CASCADE)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
