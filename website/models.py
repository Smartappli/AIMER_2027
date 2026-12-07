import uuid
from typing import TYPE_CHECKING, ClassVar

from django.db import models
from django.utils.translation import gettext_lazy as _
from django_tenants.models import DomainMixin
from tenant_users.tenants.models import TenantBase


class Client(TenantBase):
    if TYPE_CHECKING:
        # TenantMixin inherits Django's model and manager in an untyped package.
        _default_manager: ClassVar[models.Manager["Client"]]

    name = models.CharField(max_length=100)
    parent_hospital = models.ForeignKey(
        "self",
        related_name="teams",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        editable=False,
        verbose_name=_("Hôpital de rattachement"),
    )
    paid_until = models.DateField(null=True, blank=True)
    on_trial = models.BooleanField(default=False)
    created_on = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name = _("Établissement de santé")
        verbose_name_plural = _("Établissements de santé")
        constraints = [
            models.UniqueConstraint(
                fields=("parent_hospital", "slug"), name="unique_hospital_team"
            ),
            models.CheckConstraint(
                condition=~models.Q(pk=models.F("parent_hospital_id")), name="team_is_not_parent"
            ),
        ]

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


class ImagingJob(models.Model):
    class Task(models.TextChoices):
        SEGMENT = "segment", _("Entraînement de segmentation")
        COUNT = "count", _("Comptage d’instances")
        FEDERATED = "federated", _("Entraînement fédéré")

    class State(models.TextChoices):
        UPLOAD = "upload", _("Transfert")
        QUEUED = "queued", _("En attente")
        RUNNING = "running", _("En cours")
        DONE = "done", _("Terminé")
        FAILED = "failed", _("Échec")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="imaging_jobs")
    task = models.CharField(max_length=16, choices=Task)
    state = models.CharField(max_length=10, choices=State, default=State.UPLOAD)
    inputs = models.JSONField(default=list)
    epochs = models.PositiveSmallIntegerField(default=1)
    encoder = models.CharField(max_length=40, default="resnet18")
    decoder = models.CharField(max_length=40, default="unet")
    study = models.CharField(max_length=100, blank=True)
    completed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    attempt = models.PositiveIntegerField(default=0)
    lease = models.UUIDField(null=True)
    expires = models.DateTimeField(null=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["hospital", "state", "created"], name="hospital_job_queue")]
