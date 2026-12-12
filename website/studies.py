"""Owner-authorized model training across independent hospital workers."""

from typing import cast

from asgiref.sync import sync_to_async
from botocore.exceptions import BotoCoreError, ClientError
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy as tr
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django_tenants.utils import get_public_schema_name

from . import storage
from .forms import LocalTrainingForm
from .imaging_views import available_tasks, require_owner, stream_result
from .models import Domain, ImagingJob, ModelStudy, StudySite


class ModelChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.get_task_display()} · {obj.created:%Y-%m-%d %H:%M} · {str(obj.pk)[:8]}"


class StudyForm(forms.Form):
    title = forms.CharField(max_length=100, label=tr("Nom de l’étude"))
    seed = ModelChoice(queryset=ImagingJob.objects.none(), label=tr("Modèle de départ"))
    mode = forms.ChoiceField(choices=ModelStudy.Mode.choices, label=tr("Mode d’entraînement"))
    poisoning_profile = forms.ChoiceField(
        choices=ModelStudy.PoisoningProfile.choices,
        initial=ModelStudy.PoisoningProfile.V2,
        label=tr("Profil anti-empoisonnement"),
        widget=forms.Select(attrs={"aria-describedby": "poisoning-profile-help"}),
    )
    rounds = forms.IntegerField(
        min_value=1, max_value=100, initial=1, required=False, label=tr("Rondes Flower")
    )
    participants = forms.CharField(
        label=tr("Domaines des participants, dans l’ordre"),
        help_text=tr(
            "Séparez les domaines par des virgules, par exemple beta.localhost, gamma.localhost."
        ),
    )

    def __init__(self, tenant, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if self.initial.get("poisoning_profile") == "":
            profile = cast(forms.ChoiceField, self.fields["poisoning_profile"])
            profile.required = False
            profile.choices = [
                ("", tr("Conserver la politique existante")),
                *ModelStudy.PoisoningProfile.choices,
            ]
        if settings.FEDERATION_REQUIRE_FHE:
            cast(forms.ChoiceField, self.fields["mode"]).choices = [
                (value, label)
                for value, label in ModelStudy.Mode.choices
                if value != ModelStudy.Mode.AVERAGE
            ]
        cast(ModelChoice, self.fields["seed"]).queryset = ImagingJob.objects.filter(
            hospital=tenant,
            state=ImagingJob.State.DONE,
            task__in=[
                ImagingJob.Task.SEGMENT,
                ImagingJob.Task.FEDERATED,
                ImagingJob.Task.TRAIN_COUNTER,
            ],
        ).order_by("-created")

    def clean_participants(self):
        names = [
            name.strip().lower().rstrip(".")
            for name in self.cleaned_data["participants"].split(",")
        ]
        domains = {
            item.domain: item.tenant
            for item in Domain.objects.filter(domain__in=names)
            .exclude(tenant__schema_name=get_public_schema_name())
            .select_related("tenant")
        }
        if any(name not in domains for name in names):
            raise ValidationError(_("Un domaine de participant est inconnu."))
        tenants = [domains[name] for name in names]
        if len(set(tenants)) != len(tenants) or not any(t != self.tenant for t in tenants):
            raise ValidationError(
                _(
                    "Invitez au moins un autre établissement et indiquez chaque participant une seule fois."
                )
            )
        if any(ImagingJob.Task.TRAIN_COUNTER not in dict(available_tasks(t)) for t in tenants):
            raise ValidationError(
                _("Chaque équipe participante doit disposer de son propre worker.")
            )
        return tenants

    def clean(self):
        data = super().clean()
        if data and data.get("mode") == ModelStudy.Mode.AVERAGE:
            if len(data.get("participants", [])) < 2:
                self.add_error(
                    "participants", _("Une moyenne fédérée demande au moins deux sites.")
                )
        elif data and (data.get("rounds") or 1) != 1:
            self.add_error("rounds", _("Les rondes s’appliquent à la moyenne fédérée."))
        return data


def visible(tenant):
    invitations = StudySite.objects.filter(tenant=tenant).values("study_id")
    return ModelStudy.objects.filter(
        Q(seed__hospital=tenant) | Q(pk__in=invitations)
    ).select_related("seed__hospital")


@transaction.atomic
def create(tenant, data, pk=None):
    if settings.FEDERATION_REQUIRE_FHE and data["mode"] == ModelStudy.Mode.AVERAGE:
        raise ValidationError(_("Use Federated training for encrypted aggregation."))
    seed = get_object_or_404(
        ImagingJob.objects.select_for_update(),
        pk=data["seed"].pk,
        hospital=tenant,
        state=ImagingJob.State.DONE,
    )
    if pk:
        study = get_object_or_404(
            ModelStudy.objects.select_for_update(), pk=pk, seed__hospital=tenant
        )
        if study.cancelled or study.training_jobs.exists():
            raise ValidationError(_("Cette étude a déjà démarré ou a été annulée."))
        study.sites.all().delete()
    else:
        study = ModelStudy()
    profile = data.get("poisoning_profile", "")
    if profile not in ModelStudy.PoisoningProfile.values and not (
        pk and not study.poisoning_profile and profile == ""
    ):
        raise ValidationError(_("Profil anti-empoisonnement invalide."))
    storage.share_checkpoint(seed, storage.client())
    study.title, study.seed, study.mode = data["title"], seed, data["mode"]
    study.poisoning_profile = profile
    study.rounds = data.get("rounds") or 1
    study.save()
    StudySite.objects.bulk_create(
        [
            StudySite(study=study, tenant=site, position=position)
            for position, site in enumerate(data["participants"], start=1)
        ]
    )
    return study


def sites_in_order(study):
    return list(study.sites.select_related("job", "tenant__parent_hospital").order_by("position"))


def contribution_history(study, sites, tenant):
    positions = {site.tenant_id: site.position for site in sites}
    jobs = (
        study.training_jobs.select_related("hospital")
        .only(
            "hospital__name",
            "iteration",
            "aggregate",
            "state",
            "expires",
            "completed",
            "total",
            "resources",
        )
        .annotate(
            has_card=Q(
                hospital=tenant, state__in=[ImagingJob.State.DONE, ImagingJob.State.QUARANTINE]
            )
            & ~Q(review={})
        )
    )
    rows = [(job, positions.get(job.hospital_id)) for job in jobs]
    return sorted(
        rows, key=lambda row: (row[0].iteration, row[0].aggregate, row[1] or 0, row[0].pk)
    )


def starting_model(study, sites, site):
    if study.mode != ModelStudy.Mode.SUCCESSIVE or site.position == 1:
        return study.seed
    previous = sites[site.position - 2].job
    return previous if previous and previous.state == ImagingJob.State.DONE else None


@transaction.atomic
def enroll(pk, tenant, values):
    study = get_object_or_404(visible(tenant).select_for_update(of=("self",)), pk=pk)
    if settings.FEDERATION_REQUIRE_FHE and study.mode == ModelStudy.Mode.AVERAGE:
        raise ValidationError(_("Use Federated training for encrypted aggregation."))
    sites = sites_in_order(study)
    site = next((s for s in sites if s.tenant_id == tenant.pk), None)
    if not site:
        raise Http404
    if study.cancelled or site.declined:
        raise ValidationError(_("La participation à cette étude est fermée."))
    parent = starting_model(study, sites, site)
    if not parent:
        raise ValidationError(_("Le modèle de l’étape précédente est en attente."))
    if site.job_id:
        job = ImagingJob.objects.select_for_update().get(pk=site.job_id)
        if job.state != ImagingJob.State.FAILED:
            return
        job.state = ImagingJob.State.QUEUED
        job.dataset, job.epochs = values["dataset"], values["epochs"]
        job.compute_preference = values.get("compute_preference") or ImagingJob.Compute.AUTO
        job.completed = job.total = 0
        job.save(
            update_fields=["state", "dataset", "epochs", "compute_preference", "completed", "total"]
        )
        return
    task = (
        ImagingJob.Task.TRAIN_COUNTER
        if parent.task == ImagingJob.Task.TRAIN_COUNTER
        else ImagingJob.Task.SEGMENT
    )
    site.job = ImagingJob.objects.create(
        hospital=tenant,
        task=task,
        parent_model=parent,
        review_policy=parent.review_policy,
        dataset=values["dataset"],
        epochs=values["epochs"],
        compute_preference=values.get("compute_preference") or ImagingJob.Compute.AUTO,
        encoder=parent.encoder,
        decoder=parent.decoder,
        study=str(study.pk),
        model_study=study,
        state=ImagingJob.State.QUEUED,
    )
    site.save(update_fields=["job"])


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
async def index(request, pk=None):
    await require_owner(request)
    initial = {}
    if pk:
        existing = await sync_to_async(get_object_or_404)(
            ModelStudy.objects.filter(seed__hospital=request.tenant), pk=pk
        )
        names = [
            domain
            async for domain in Domain.objects.filter(
                tenant__study_invitations__study=existing,
                is_primary=True,
            )
            .order_by("tenant__study_invitations__position")
            .values_list("domain", flat=True)
        ]
        initial = {
            "title": existing.title,
            "seed": existing.seed_id,
            "mode": existing.mode,
            "poisoning_profile": existing.poisoning_profile,
            "rounds": existing.rounds,
            "participants": ", ".join(names),
        }
    form = StudyForm(
        request.tenant, request.POST if request.method == "POST" else None, initial=initial
    )
    if request.method == "POST" and await sync_to_async(form.is_valid)():
        try:
            study = await sync_to_async(create)(request.tenant, form.cleaned_data, pk)
        except ValidationError as exc:
            form.add_error(None, exc)
        except BotoCoreError, ClientError:
            form.add_error(None, _("Le stockage du modèle est indisponible."))
        else:
            return redirect("website:study", pk=study.pk)
    return await sync_to_async(render)(
        request,
        "website/studies.html",
        {
            "form": form,
            "editing": bool(pk),
            "studies": visible(request.tenant).order_by("-created"),
        },
        status=400 if form.is_bound else 200,
    )


def final_model(study, sites):
    if study.cancelled:
        return None
    if study.mode == ModelStudy.Mode.AVERAGE:
        return study.training_jobs.filter(
            aggregate=True, iteration=study.rounds, state=ImagingJob.State.DONE
        ).first()
    last = sites[-1].job
    if study.mode == ModelStudy.Mode.SUCCESSIVE and last and last.state == ImagingJob.State.DONE:
        return last
    return None


@transaction.atomic
def cancel(study_id):
    study = ModelStudy.objects.select_for_update().get(pk=study_id)
    study.cancelled = True
    study.save(update_fields=["cancelled"])
    study.training_jobs.filter(
        state__in=[ImagingJob.State.QUEUED, ImagingJob.State.RUNNING, ImagingJob.State.REVIEW]
    ).update(
        state=ImagingJob.State.CANCELLED,
        lease=None,
        expires=None,
    )


@transaction.atomic
def manage(study_id, tenant, action):
    study = get_object_or_404(visible(tenant).select_for_update(of=("self",)), pk=study_id)
    if action == "decline":
        site = get_object_or_404(StudySite, study=study, tenant=tenant, job__isnull=True)
        site.declined = True
        site.save(update_fields=["declined"])
    elif action == "cancel" and study.seed.hospital_id == tenant.pk:
        cancel(study_id)
    elif (
        action == "retry-aggregate" and study.seed.hospital_id == tenant.pk and not study.cancelled
    ):
        job = get_object_or_404(study.training_jobs, aggregate=True, state=ImagingJob.State.FAILED)
        job.state, job.completed, job.total = ImagingJob.State.QUEUED, 0, 0
        job.save(update_fields=["state", "completed", "total"])
    else:
        raise Http404


@login_required
@require_POST
async def action(request, pk):
    await require_owner(request)
    await sync_to_async(manage)(pk, request.tenant, request.POST.get("action"))
    return redirect("website:study", pk=pk)


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
async def detail(request, pk):
    await require_owner(request)
    tenant = request.tenant
    study = await sync_to_async(get_object_or_404)(visible(tenant), pk=pk)
    form = LocalTrainingForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            await sync_to_async(enroll)(pk, tenant, form.cleaned_data)
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            return redirect("website:study", pk=pk)
    sites = await sync_to_async(sites_in_order)(study)
    contributions = await sync_to_async(contribution_history)(study, sites, tenant)
    mine = next((site for site in sites if site.tenant_id == tenant.pk), None)
    available = (
        mine
        and not study.cancelled
        and not mine.declined
        and (not mine.job or mine.job.state == ImagingJob.State.FAILED)
        and starting_model(study, sites, mine)
    )
    return await sync_to_async(render)(
        request,
        "website/study.html",
        {
            "study": study,
            "sites": sites,
            "can_train": bool(available),
            "mine": mine,
            "form": form,
            "final": await sync_to_async(final_model)(study, sites),
            "organizer": study.seed.hospital_id == tenant.pk,
            "can_edit": not study.cancelled and not contributions,
            "contributions": contributions,
        },
        status=400 if form.is_bound else 200,
    )


@login_required
@never_cache
@require_GET
async def result(request, pk):
    await require_owner(request)
    study = await sync_to_async(get_object_or_404)(visible(request.tenant), pk=pk)
    job = await sync_to_async(final_model)(study, await sync_to_async(sites_in_order)(study))
    if not job:
        raise Http404
    return await stream_result(
        storage.checkpoint_key(job),
        job.pk,
        f"user:{(await request.auser()).pk}@{request.tenant.pk}",
    )
