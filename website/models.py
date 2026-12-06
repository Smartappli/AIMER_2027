import uuid
from typing import TYPE_CHECKING, ClassVar

from django.db import models
from django_tenants.models import DomainMixin
from tenant_users.tenants.models import TenantBase


class Client(TenantBase):
    if TYPE_CHECKING:
        # TenantMixin inherits Django's model and manager in an untyped package.
        _default_manager: ClassVar[models.Manager["Client"]]

    name = models.CharField(max_length=100)
    paid_until = models.DateField(null=True, blank=True)
    on_trial = models.BooleanField(default=False)
    created_on = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.name


class Domain(DomainMixin):
    pass


class MembershipInvitation(models.Model):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    sent_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("tenant", "email"), name="unique_invitation_per_tenant_email"
            )
        ]
