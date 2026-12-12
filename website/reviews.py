"""Only the independent release worker can promote a frozen model."""

import json
import secrets
from datetime import timedelta
from uuid import uuid4

from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from imaging.workshop_ml.review_evidence import (
    has_provenance,
    release_decision,
    valid_sha256,
    valid_site,
)

from . import storage
from .jobs import advance_round, eligible_models
from .models import ImagingJob, ModelStudy


@transaction.atomic
def claim():
    now = timezone.now()
    job = (
        eligible_models()
        .select_related("model_study", "parent_model")
        .select_for_update(skip_locked=True, of=("self",))
        .filter(state=ImagingJob.State.REVIEW)
        .filter(Q(review_expires__isnull=True) | Q(review_expires__lte=now))
        .order_by("created")
        .first()
    )
    if not job:
        return None
    s3 = storage.client("service:model-release")
    storage.share_checkpoint(job, s3)
    job.review_lease = uuid4()
    job.review_expires = now + timedelta(minutes=30)
    job.save(update_fields=["review_lease", "review_expires"])
    assignment = storage.assignment(job, actor="service:model-release")
    return {
        "id": str(job.pk),
        "lease": str(job.review_lease),
        "attempt": job.attempt,
        "round": job.iteration,
        "study": str(job.model_study_id or job.study or job.pk),
        "origin": job.hospital.review_site,
        "dataset": job.dataset or ("federation" if job.task == job.Task.FEDERATED else "uploads"),
        "profile": "count"
        if job.task == job.Task.TRAIN_COUNTER
        else f"{job.decoder}-{job.encoder}",
        "aggregate": job.aggregate,
        "task": job.task,
        "policy": job.review_policy,
        **(
            {"poisoning_profile": job.model_study.poisoning_profile}
            if job.model_study and job.model_study.poisoning_profile
            else {}
        ),
        "previous_policies": {
            site: record.get("policy_digest")
            for site, record in (
                job.parent_model.review.get("sites", {}) if job.parent_model_id else {}
            ).items()
        },
        "candidate": storage.signed(s3, "get_object", storage.checkpoint_key(job)),
        "parent_model": assignment["parent_model"],
        "contributions": assignment["contributions"],
    }


@transaction.atomic
def decide(pk, lease, report):
    # Use the same lock order as cancellation and round advancement.
    study = (
        ModelStudy.objects.select_for_update()
        .filter(pk__in=ImagingJob.objects.filter(pk=pk).values("model_study_id"))
        .first()
    )
    job = ImagingJob.objects.select_for_update().filter(pk=pk).first()
    if not job or not job.review_lease or str(job.review_lease) != lease:
        return 409
    if job.state in (job.State.DONE, job.State.QUARANTINE):
        return 200 if job.review == report else 409
    if (
        job.state != job.State.REVIEW
        or not job.review_expires
        or job.review_expires <= timezone.now()
    ):
        return 409
    if not isinstance(report, dict) or not valid_sha256(report.get("digest")):
        return 400
    if "secure_round" in report and not valid_sha256(report["secure_round"]):
        return 400
    baseline = report.get("baseline")
    if "baseline" in report and baseline != "hospital-reference" and not valid_sha256(baseline):
        return 400
    sites = report.get("sites")
    expected = set(settings.MODEL_REVIEW_SITES)
    if len(expected) != 3 or not isinstance(sites, dict) or sites.keys() != expected:
        return 400
    metrics = ("recall", "mae") if job.task == job.Task.TRAIN_COUNTER else ("dice",)
    if report.get("policy") != job.review_policy or not all(
        valid_site(s, metrics) for s in sites.values()
    ):
        return 400
    decision = release_decision(sites)
    if report.get("decision") != decision:
        return 400
    blocked = decision == "quarantine"
    if (
        settings.FEDERATION_REQUIRE_FHE
        and job.task == job.Task.FEDERATED
        and not blocked
        and "secure_round" not in report
    ):
        return 400
    if not blocked:
        if (
            study
            and study.poisoning_profile
            and (
                report.get("poisoning_profile") != study.poisoning_profile
                or any(
                    site.get("poisoning_profile") != study.poisoning_profile
                    for site in sites.values()
                )
            )
        ):
            return 400
        samples = report.get("samples")
        if type(samples) is not int or samples < 1:
            return 400
        parent = job.parent_model
        if parent:
            if not valid_sha256(baseline) or baseline != parent.review.get("digest"):
                return 400
            if any(
                s["policy_digest"] != parent.review["sites"][k]["policy_digest"]
                for k, s in sites.items()
            ):
                return 400
        elif job.task == job.Task.FEDERATED and "secure_round" in report:
            if not valid_sha256(baseline):
                return 400
        elif baseline != "hospital-reference":
            return 400
        if job.task == job.Task.FEDERATED and "secure_round" in report:
            if study or job.aggregate or parent:
                return 400
        elif not job.aggregate:
            origin = job.hospital.review_site
            evidence = sites.get(origin, {})
            if (
                type(evidence.get("samples")) is not int
                or evidence["samples"] != samples
                or not has_provenance(evidence)
            ):
                return 400
        elif not study or samples != sum(
            j.review["samples"]
            for j in study.training_jobs.filter(
                iteration=job.iteration, aggregate=False, state=job.State.DONE
            )
        ):
            return 400
    job.review = report
    job.review_recorded_at = timezone.now()
    job.state = job.State.QUARANTINE if blocked else job.State.DONE
    job.save(update_fields=["review", "review_recorded_at", "state"])
    if not blocked and study and study.mode == ModelStudy.Mode.AVERAGE:
        advance_round(study, job)
    return 200


@csrf_exempt
@never_cache
@require_POST
async def review_worker(request, pk=None):
    token = settings.MODEL_REVIEW_TOKEN
    if (
        not token
        or token in settings.WORKER_TOKENS.values()
        or not secrets.compare_digest(
            request.headers.get("Authorization", "").encode(), f"Bearer {token}".encode()
        )
    ):
        raise PermissionDenied
    if pk is None:
        return JsonResponse({"job": await sync_to_async(claim)()})
    try:
        body = json.loads(request.body)
        if not isinstance(body, dict):
            raise ValueError
    except ValueError, UnicodeError:
        return JsonResponse({}, status=400)
    status = await sync_to_async(decide)(pk, body.get("lease"), body.get("report"))
    return JsonResponse({}, status=status)
