"""Only the independent release worker can promote a frozen model."""

import json
import math
import re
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

from . import storage
from .jobs import advance_round, eligible_models
from .models import ImagingJob, ModelStudy


def valid_site(entry, metrics):
    if not isinstance(entry, dict) or not isinstance(entry.get("reasons"), list):
        return False
    measures = entry.get("metrics")
    if not isinstance(measures, dict) or any(
        not isinstance(k, str)
        or not re.fullmatch(
            r"(?:relative_update|class_shift|[A-Za-z0-9_-]{1,80}\.(?:dice|mae|recall)\.(?:reference|candidate))",
            k,
        )
        or type(v) not in (int, float)
        or not math.isfinite(v)
        or v < 0
        for k, v in measures.items()
    ):
        return False
    if entry["reasons"]:
        return all(
            isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,120}", s)
            for s in entry["reasons"]
        )
    if (
        not re.fullmatch("[0-9a-f]{64}", str(entry.get("policy_digest", "")))
        or "relative_update" not in measures
    ):
        return False
    devices = {k.split(".")[0] for k in measures if k.endswith(".candidate")}
    return bool(devices) and all(
        f"{dev}.{metric}.{kind}" in measures
        for dev in devices
        for metric in metrics
        for kind in ("reference", "candidate")
    )


@transaction.atomic
def claim():
    now = timezone.now()
    job = (
        eligible_models()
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
    source = job.hospital.parent_hospital or job.hospital
    assignment = storage.assignment(job, actor="service:model-release")
    return {
        "id": str(job.pk),
        "lease": str(job.review_lease),
        "attempt": job.attempt,
        "round": job.iteration,
        "study": str(job.model_study_id or job.study or job.pk),
        "origin": source.schema_name,
        "dataset": job.dataset or ("federation" if job.task == job.Task.FEDERATED else "uploads"),
        "profile": "count"
        if job.task == job.Task.TRAIN_COUNTER
        else f"{job.decoder}-{job.encoder}",
        "aggregate": job.aggregate,
        "policy": job.review_policy,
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
    if not isinstance(report, dict) or not re.fullmatch(
        "[0-9a-f]{64}", str(report.get("digest", ""))
    ):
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
    blocked = any(s["reasons"] for s in sites.values())
    if report.get("decision") != ("quarantine" if blocked else "approved"):
        return 400
    if not blocked:
        samples = report.get("samples")
        if type(samples) is not int or samples < 1:
            return 400
        parent = job.parent_model
        if parent:
            if report.get("baseline") != parent.review.get("digest"):
                return 400
            if any(
                s["policy_digest"] != parent.review["sites"][k]["policy_digest"]
                for k, s in sites.items()
            ):
                return 400
        elif report.get("baseline") != "hospital-reference":
            return 400
        if not job.aggregate:
            origin = (job.hospital.parent_hospital or job.hospital).schema_name
            evidence = sites.get(origin, {})
            if (
                evidence.get("samples") != samples
                or not evidence.get("data_version")
                or "class_shift" not in evidence["metrics"]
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
    job.state = job.State.QUARANTINE if blocked else job.State.DONE
    job.save(update_fields=["review", "state"])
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
