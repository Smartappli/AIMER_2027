from tenant_users.tenants.models import UserProfile


class User(UserProfile):
    """Identité partagée entre les locataires auxquels le compte appartient."""

    class Meta:
        verbose_name = "compte"
        verbose_name_plural = "comptes"
