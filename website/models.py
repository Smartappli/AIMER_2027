import secrets
import uuid
from typing import TYPE_CHECKING, ClassVar

from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_tenants.models import DomainMixin
from django_tenants.utils import get_public_schema_name
from tenant_users.tenants.models import TenantBase


class Client(TenantBase):
    class InstitutionType(models.TextChoices):
        HOSPITAL = "hospital", _("Hôpital")
        RESEARCH_CENTER = "research_center", _("Centre de recherche")
        UNIVERSITY = "university", _("Université")

    if TYPE_CHECKING:
        # TenantMixin inherits Django's model and manager in an untyped package.
        _default_manager: ClassVar[models.Manager["Client"]]

    name = models.CharField(max_length=100)
    institution_type = models.CharField(
        _("Type d’établissement"), max_length=16, choices=InstitutionType, blank=True, default=""
    )
    parent_hospital = models.ForeignKey(
        "self",
        related_name="teams",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        editable=False,
        verbose_name=_("Établissement de rattachement"),
    )
    paid_until = models.DateField(null=True, blank=True)
    on_trial = models.BooleanField(default=False)
    created_on = models.DateField(auto_now_add=True)

    class Meta:
        verbose_name = _("Établissement")
        verbose_name_plural = _("Établissements")
        constraints = [
            models.UniqueConstraint(
                fields=("parent_hospital", "slug"), name="unique_hospital_team"
            ),
            models.CheckConstraint(
                condition=~models.Q(pk=models.F("parent_hospital_id")), name="team_is_not_parent"
            ),
            models.CheckConstraint(
                condition=models.Q(parent_hospital__isnull=True) | models.Q(institution_type=""),
                name="team_inherits_institution_type",
            ),
        ]

    @property
    def review_site(self) -> str:
        hospital = self.parent_hospital or self
        if hospital.slug in settings.MODEL_REVIEW_SITES:
            return hospital.slug
        return hospital.schema_name

    def save(self, *args, **kwargs):
        if (
            self._state.adding
            and not self.institution_type
            and not self.parent_hospital_id
            and self.schema_name != get_public_schema_name()
        ):
            self.institution_type = self.InstitutionType.HOSPITAL
        super().save(*args, **kwargs)

    @property
    def institution_label(self):
        institution = self.parent_hospital or self
        if institution.schema_name == get_public_schema_name():
            return _("Administration centrale")
        return institution.get_institution_type_display()

    @property
    def team_section_title(self):
        return {
            self.InstitutionType.HOSPITAL.value: _("Services cliniques et équipes"),
            self.InstitutionType.RESEARCH_CENTER.value: _("Laboratoires et équipes"),
            self.InstitutionType.UNIVERSITY.value: _("Facultés, laboratoires et équipes"),
        }.get(self.institution_type, _("Services et équipes"))

    def __str__(self):
        return self.name


class Domain(DomainMixin):
    pass


class PresenterPreference(models.Model):
    class Avatar(models.TextChoices):
        NORA = "nora", _("Nora · Nurse")
        MALIK = "malik", _("Malik · Radiologist")
        LIN = "lin", _("Lin · Imaging researcher")
        ASHA = "asha", _("Asha · Physician-scientist")
        AMARA = "amara", _("Amara · Biomedical engineer")
        YOUSSEF = "youssef", _("Youssef · Nurse")
        SALMA = "salma", _("Salma · Hospital pharmacist")
        NONE = "none", _("Text only")

    tenant = models.ForeignKey(Client, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    avatar = models.CharField(max_length=8, choices=Avatar)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("tenant", "user"), name="unique_workspace_presenter")
        ]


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


def current_review_policy():
    return settings.MODEL_REVIEW_POLICY


class RecordAccess(models.Model):
    created = models.DateTimeField(auto_now_add=True)
    institution = models.CharField(max_length=32, db_index=True)
    actor = models.CharField(max_length=128)
    object_digest = models.CharField(max_length=64)
    operation = models.CharField(max_length=12)
    outcome = models.CharField(max_length=12)


class TenantActivity(models.Model):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE)
    user_id = models.PositiveBigIntegerField()
    created = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=64)
    method = models.CharField(max_length=8)
    status = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveBigIntegerField()

    class Meta:
        indexes = [models.Index(fields=["tenant", "-id"], name="tenant_activity_recent")]


def new_search_key():
    return secrets.token_bytes(32)


class KnowledgeBase(models.Model):
    class Scope(models.TextChoices):
        PERSONAL = "personal", _("Personal")
        GROUP = "group", _("Group")
        TENANT = "tenant", _("Entire workspace")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    scope = models.CharField(max_length=8, choices=Scope.choices)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="shared_knowledge_bases"
    )
    search_key = models.BinaryField(default=new_search_key, editable=False)


class KnowledgeDocument(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    base = models.ForeignKey(KnowledgeBase, on_delete=models.CASCADE, related_name="documents")
    title = models.CharField(max_length=160)
    sealed = models.BinaryField()
    sealed_pdf = models.BinaryField(null=True)
    pdf_sha256 = models.CharField(max_length=64, blank=True)
    pdf_series = models.UUIDField(null=True)
    pdf_version = models.PositiveIntegerField(default=0)
    superseded = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    indexed = models.BooleanField(default=False)
    embedding_indexed = models.BooleanField(default=False)
    withdrawn = models.BooleanField(default=False)


class KnowledgePassage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        KnowledgeDocument, on_delete=models.CASCADE, related_name="passages"
    )
    ordinal = models.PositiveSmallIntegerField()
    page = models.PositiveSmallIntegerField(null=True)
    terms = ArrayField(models.CharField(max_length=32))

    class Meta:
        indexes = [GinIndex(fields=["terms"], name="workspace_passage_terms")]
        constraints = [
            models.UniqueConstraint(fields=["document", "ordinal"], name="unique_workspace_passage")
        ]


class ComputeNode(models.Model):
    tenant = models.ForeignKey(Client, on_delete=models.CASCADE)
    name = models.SlugField(max_length=48)
    devices = models.JSONField(default=list)
    last_seen = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("tenant", "name"), name="unique_tenant_compute_node")
        ]


class ImagingJob(models.Model):
    class Compute(models.TextChoices):
        AUTO = "auto", _("Automatic")
        CPU = "cpu", "CPU"
        GPU = "gpu", "GPU"
        NPU = "npu", "NPU"

    class Task(models.TextChoices):
        SEGMENT = "segment", _("Entraînement de segmentation")
        COUNT = "count", _("Comptage d’instances")
        FEDERATED = "federated", _("Entraînement fédéré")
        TRAIN_COUNTER = "train_counter", _("Entraînement du modèle de comptage")

    class State(models.TextChoices):
        UPLOAD = "upload", _("Transfert")
        QUEUED = "queued", _("En attente")
        RUNNING = "running", _("En cours")
        REVIEW = "review", _("Validation du modèle")
        QUARANTINE = "quarantine", _("Modèle en quarantaine")
        DONE = "done", _("Terminé")
        FAILED = "failed", _("Échec")
        CANCELLED = "cancelled", _("Annulé")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="imaging_jobs")
    task = models.CharField(max_length=16, choices=Task)
    state = models.CharField(max_length=10, choices=State, default=State.UPLOAD)
    inputs = models.JSONField(default=list)
    resources = models.JSONField(default=dict, blank=True)
    compute_preference = models.CharField(max_length=4, choices=Compute, default=Compute.AUTO)
    worker_node = models.ForeignKey(
        ComputeNode, on_delete=models.SET_NULL, null=True, editable=False
    )
    device = models.CharField(max_length=24, blank=True, editable=False)
    epochs = models.PositiveSmallIntegerField(default=1)
    encoder = models.CharField(max_length=40, default="resnet18")
    decoder = models.CharField(max_length=40, default="unet")
    study = models.CharField(max_length=100, blank=True)
    dataset = models.SlugField(blank=True, max_length=80)
    parent_model = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="adaptations"
    )
    checkpoint_shared = models.BooleanField(default=False, editable=False)
    review = models.JSONField(default=dict, editable=False)
    review_recorded_at = models.DateTimeField(null=True, editable=False)
    quarantine_acknowledged_at = models.DateTimeField(null=True, editable=False)
    quarantine_acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        editable=False,
        related_name="+",
    )
    review_policy = models.SlugField(default=current_review_policy, editable=False)
    review_lease = models.UUIDField(null=True, editable=False)
    review_expires = models.DateTimeField(null=True, editable=False)
    model_study = models.ForeignKey(
        "ModelStudy", on_delete=models.PROTECT, null=True, blank=True, related_name="training_jobs"
    )
    iteration = models.PositiveSmallIntegerField(default=1)
    aggregate = models.BooleanField(default=False)
    completed = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField(default=0)
    attempt = models.PositiveIntegerField(default=0)
    lease = models.UUIDField(null=True)
    expires = models.DateTimeField(null=True)
    created = models.DateTimeField(auto_now_add=True)

    @classmethod
    def waiting_for_worker(cls, now):
        return models.Q(state=cls.State.QUEUED) | (
            models.Q(state=cls.State.RUNNING)
            & (models.Q(expires__isnull=True) | models.Q(expires__lte=now))
        )

    @property
    def progress_snapshot(self):
        state = self.State(self.state)
        if state == self.State.RUNNING and (self.expires is None or self.expires <= timezone.now()):
            state = self.State.QUEUED
        queued = state == self.State.QUEUED
        return {
            "state": state,
            "label": state.label,
            "completed": 0 if queued else self.completed,
            "total": 0 if queued else self.total,
            "resources": {} if queued else self.resources,
        }

    class Meta:
        indexes = [models.Index(fields=["hospital", "state", "created"], name="hospital_job_queue")]
        constraints = [
            models.UniqueConstraint(
                fields=["model_study", "iteration"],
                condition=models.Q(aggregate=True),
                name="one_aggregate_per_study_round",
            )
        ]


class ModelStudy(models.Model):
    class Mode(models.TextChoices):
        INDIVIDUAL = "individual", _("Versions individuelles")
        SUCCESSIVE = "successive", _("Modèle commun successif")
        AVERAGE = "average", _("Moyenne fédérée Flower")

    class PoisoningProfile(models.TextChoices):
        V2 = "v2", "V2"
        V3 = "v3", "V3"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=100)
    mode = models.CharField(max_length=12, choices=Mode)
    # A study enrolled before profile selection continues under its original policy.
    poisoning_profile = models.CharField(
        _("Profil anti-empoisonnement"),
        max_length=2,
        choices=PoisoningProfile,
        blank=True,
        default="",
    )
    seed = models.ForeignKey(ImagingJob, on_delete=models.PROTECT, related_name="model_studies")
    created = models.DateTimeField(auto_now_add=True)
    rounds = models.PositiveSmallIntegerField(default=1)
    cancelled = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(poisoning_profile__in=["", "v2", "v3"]),
                name="study_valid_poisoning_profile",
            )
        ]

    def __str__(self):
        return self.title


class StudySite(models.Model):
    study = models.ForeignKey(ModelStudy, on_delete=models.CASCADE, related_name="sites")
    tenant = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="study_invitations")
    position = models.PositiveIntegerField()
    declined = models.BooleanField(default=False)
    job = models.OneToOneField(
        ImagingJob, null=True, blank=True, on_delete=models.PROTECT, related_name="study_site"
    )

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["study", "tenant"], name="unique_study_site"),
            models.UniqueConstraint(fields=["study", "position"], name="unique_study_position"),
        ]


class RecommendationPanel(models.Model):
    class Goal(models.TextChoices):
        SEGMENTATION = "segmentation", _("Segmentation")
        CLASSIFICATION = "classification", _("Classification")
        COUNT = "count", _("Comptage d’instances")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.CharField(_("Research keywords"), max_length=160)
    goal = models.CharField(_("Objectif"), max_length=16, choices=Goal)
    created = models.DateTimeField(auto_now_add=True)
    edition = models.TextField(editable=False)
    snapshots = models.JSONField(editable=False)

    class Meta:
        verbose_name = _("Blinded recommendation evaluation")
        verbose_name_plural = _("Blinded recommendation evaluations")

    def __str__(self):
        return self.question


class HospitalBallot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    panel = models.ForeignKey(RecommendationPanel, on_delete=models.PROTECT, related_name="ballots")
    hospital = models.ForeignKey(
        Client, on_delete=models.PROTECT, related_name="recommendation_ballots"
    )
    arm_order = models.JSONField(editable=False)
    ratings = models.JSONField(default=dict, editable=False)
    submitted_at = models.DateTimeField(null=True, editable=False)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, editable=False
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("panel", "hospital"), name="one_ballot_per_hospital"),
            models.UniqueConstraint(
                fields=("panel", "submitted_by"), name="one_reviewer_per_panel"
            ),
        ]
