"""One blinded, immutable institutional assessment per research panel and hospital."""

import csv
import secrets

import httpx
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Case, Count, TextChoices, Value, When
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.datastructures import MultiValueDict
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from django_tenants.utils import get_public_schema_name

from imaging.workshop_ml.descriptors import descriptors

from .models import Client, HospitalBallot, RecommendationPanel

ARMS = ("hybrid", "multiagent")
METHODS = {"hybrid": _("Hybrid retrieval"), "multiagent": _("Graph retrieval with evidence review")}
PANEL_SIZE = 3


class EvaluationStatus(TextChoices):
    OPEN = "open", _("Open for scoring")
    WAITING = "waiting", _("Waiting for other hospitals")
    READY = "ready", _("Results available")


class EvaluationFilterForm(forms.Form):
    panel = forms.UUIDField(required=False, label=_("Evaluation ID (UUID)"))
    status = forms.ChoiceField(
        required=False,
        label=_("Status"),
        choices=[("", _("All statuses")), *EvaluationStatus.choices],
    )
    goal = forms.ChoiceField(
        required=False,
        label=_("Objectif"),
        choices=[("", _("All goals")), *RecommendationPanel.Goal.choices],
    )


class PanelForm(forms.ModelForm):
    hospitals = forms.ModelMultipleChoiceField(
        label=_("Participating hospitals"),
        queryset=Client.objects.filter(
            institution_type=Client.InstitutionType.HOSPITAL, parent_hospital__isnull=True
        )
        .exclude(schema_name=get_public_schema_name())
        .order_by("name"),
    )
    packet: dict

    class Meta:
        model = RecommendationPanel
        fields = ("question", "goal", "hospitals")

    def clean_question(self):
        try:
            return descriptors({"public_query": self.cleaned_data["question"]})["query"]
        except ValueError as exc:
            raise forms.ValidationError(
                _("Use research descriptors without personal identifiers.")
            ) from exc

    def clean_hospitals(self):
        hospitals = self.cleaned_data["hospitals"]
        if len(hospitals) != PANEL_SIZE:
            raise forms.ValidationError(_("Select three distinct hospitals."))
        return hospitals

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        try:
            response = httpx.post(
                f"{settings.KNOWLEDGE_URL}/review-packet",
                json={"q": self.cleaned_data["question"], "goal": self.cleaned_data["goal"]},
                timeout=30,
                trust_env=False,
            )
            response.raise_for_status()
            packet = response.json()
            if (
                not isinstance(packet, dict)
                or not isinstance(packet.get("edition"), str)
                or not packet["edition"]
                or set(packet["arms"]) != set(ARMS)
            ):
                raise ValueError
            for arm in ARMS:
                rows = packet["arms"][arm]
                if (
                    not isinstance(rows, list)
                    or not 1 <= len(rows) <= 3
                    or any(
                        not isinstance(row, dict)
                        or set(row) != {"library", "model", "references"}
                        or not row["references"]
                        for row in rows
                    )
                ):
                    raise ValueError
            self.packet = packet
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            raise forms.ValidationError(
                _("Two complete recommendations are required to open voting.")
            ) from exc
        return data


def invite_hospitals(panel, hospitals):
    normal, reverse = list(ARMS), list(reversed(ARMS))
    orders = [normal, reverse, secrets.choice((normal, reverse))]
    secrets.SystemRandom().shuffle(orders)
    HospitalBallot.objects.bulk_create(
        [
            HospitalBallot(panel=panel, hospital=hospital, arm_order=order)
            for hospital, order in zip(hospitals, orders, strict=True)
        ]
    )


class ScoreForm(forms.Form):
    a_relevance = forms.IntegerField(min_value=1, max_value=5, label=_("A · Research relevance"))
    a_evidence = forms.IntegerField(min_value=1, max_value=5, label=_("A · Evidence support"))
    b_relevance = forms.IntegerField(min_value=1, max_value=5, label=_("B · Research relevance"))
    b_evidence = forms.IntegerField(min_value=1, max_value=5, label=_("B · Evidence support"))

    def clean(self):
        data = super().clean()
        if set(self.data) - self.fields.keys() - {"csrfmiddlewaretoken"} or (
            isinstance(self.data, MultiValueDict)
            and any(len(values) != 1 for _, values in self.data.lists())
        ):
            raise forms.ValidationError(_("Submit one score for each criterion."))
        return data


def hospital_ballots(request):
    hospital = request.tenant
    if (
        hospital.parent_hospital_id
        or hospital.institution_type != Client.InstitutionType.HOSPITAL
        or not hospital.user_set.filter(pk=request.user.pk).exists()
    ):
        raise PermissionDenied
    return HospitalBallot.objects.filter(hospital=hospital).select_related("panel")


@transaction.atomic
def record_vote(ballot, user, ratings):
    # All three sites acquire their panel lock first, including concurrent votes by the same user.
    panel = RecommendationPanel.objects.select_for_update().get(pk=ballot.panel_id)
    current = panel.ballots.get(pk=ballot.pk)
    if current.submitted_at:
        return current.submitted_by_id == user.pk and current.ratings == ratings
    if panel.ballots.filter(submitted_by=user).exists():
        return False
    current.submitted_at = timezone.now()
    current.submitted_by = user
    current.ratings = ratings
    current.save(update_fields=("submitted_at", "submitted_by", "ratings"))
    return True


def results(ballot):
    submissions = list(ballot.panel.ballots.filter(submitted_at__isnull=False))
    if len(submissions) != PANEL_SIZE:
        return []
    rows = []
    for label, arm in zip("AB", ballot.arm_order, strict=True):
        scores = [b.ratings["ab"[b.arm_order.index(arm)] + "_relevance"] for b in submissions]
        support = [b.ratings["ab"[b.arm_order.index(arm)] + "_evidence"] for b in submissions]
        rows.append(
            {
                "label": label,
                "arm": arm,
                "method": METHODS[arm],
                "relevance": sum(scores) / PANEL_SIZE,
                "evidence": sum(support) / PANEL_SIZE,
            }
        )
    return rows


@login_required
@never_cache
@require_GET
def index(request):
    ballots = hospital_ballots(request)
    form = EvaluationFilterForm(request.GET)
    if not form.is_valid():
        return render(request, "website/evaluations.html", {"form": form}, status=400)
    ballots = (
        ballots.only("panel__question", "panel__goal", "panel__created", "submitted_at")
        .alias(submissions=Count("panel__ballots__submitted_at"))
        .annotate(
            status=Case(
                When(submissions=PANEL_SIZE, then=Value(EvaluationStatus.READY.value)),
                When(submitted_at__isnull=True, then=Value(EvaluationStatus.OPEN.value)),
                default=Value(EvaluationStatus.WAITING.value),
            )
        )
        .order_by("-panel__created", "pk")
    )
    if panel := form.cleaned_data["panel"]:
        ballots = ballots.filter(panel_id=panel)
    if goal := form.cleaned_data["goal"]:
        ballots = ballots.filter(panel__goal=goal)
    if status := form.cleaned_data["status"]:
        ballots = ballots.filter(status=status)
    rows = [(ballot, EvaluationStatus(ballot.status).label) for ballot in ballots]
    return render(
        request,
        "website/evaluations.html",
        {"form": form, "rows": rows, "filtered": bool(panel or goal or status)},
    )


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def ballot(request, pk):
    vote = get_object_or_404(hospital_ballots(request), pk=pk)
    status = 200
    form = ScoreForm(request.POST if request.method == "POST" else None)
    if request.method == "POST":
        if not form.is_valid():
            status = 400
        elif record_vote(vote, request.user, form.cleaned_data):
            return redirect("website:ballot", pk=pk)
        else:
            form.add_error(
                None, _("This evaluation already has a submission from this hospital or reviewer.")
            )
            status = 409
    alternatives = list(
        zip("AB", (vote.panel.snapshots[arm] for arm in vote.arm_order), strict=True)
    )
    outcome = results(vote)
    return render(
        request,
        "website/ballot.html",
        {
            "question": vote.panel.question,
            "alternatives": alternatives,
            "form": form,
            "submitted": vote.submitted_at,
            "results": outcome,
            "closed_panel": vote.panel if outcome else None,
            "ballot_id": vote.pk,
        },
        status=status,
    )


@login_required
@never_cache
@require_GET
def ballot_results(request, pk):
    vote = hospital_ballots(request).filter(pk=pk).first()
    if not vote or not (outcome := results(vote)):
        return HttpResponseNotFound()
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="aimer-evaluation-{vote.panel_id}.csv"'
    writer = csv.writer(response)
    writer.writerow(("panel_id", "method", "hospitals", "mean_relevance", "mean_evidence"))
    for row in sorted(outcome, key=lambda row: row["arm"]):
        writer.writerow(
            (
                vote.panel_id,
                row["arm"],
                PANEL_SIZE,
                f"{row['relevance']:.2f}",
                f"{row['evidence']:.2f}",
            )
        )
    return response
