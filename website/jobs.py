from datetime import timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import ImagingJob
from .storage import assignment, client, result_key, signed


def worker_scope(hospital):
    # Federated jobs read a local dataset mounted for one specific tenant.
    # Uploaded images can be processed by that tenant or its hospital's worker.
    return Q(hospital=hospital) | (
        Q(hospital__parent_hospital=hospital) & ~Q(task=ImagingJob.Task.FEDERATED)
    )


@transaction.atomic
def claim(hospital):
    now = timezone.now()
    candidates = ImagingJob.objects.select_for_update(skip_locked=True, of=("self",)).filter(
        worker_scope(hospital)
    )
    job = (
        candidates.filter(
            Q(state=ImagingJob.State.QUEUED) | Q(state=ImagingJob.State.RUNNING, expires__lte=now)
        )
        .order_by("created")
        .first()
    )
    if not job:
        return None
    job.lease = uuid4()
    job.attempt += 1
    job.completed = job.total = 0
    job.state = job.State.RUNNING
    job.expires = now + timedelta(minutes=5)
    job.save()
    return assignment(job)


@transaction.atomic
def update(hospital, pk, data):
    from django.conf import settings

    now = timezone.now()
    job = (
        ImagingJob.objects.select_for_update(of=("self",))
        .filter(worker_scope(hospital), pk=pk, state=ImagingJob.State.RUNNING, expires__gt=now)
        .first()
    )
    if not job or str(job.lease) != data.get("lease"):
        return 409, {}
    action = data.get("action")
    response = {}
    if action == "progress":
        done, total = data.get("completed"), data.get("total")
        if (
            type(total) is not int
            or type(done) is not int
            or not 0 < total <= 2_147_483_647
            or not job.completed <= done <= total
            or job.total not in (0, total)
        ):
            return 400, {}
        job.completed, job.total = done, total
    elif action == "output":
        response["url"] = signed(client(), "put_object", result_key(job))
    elif action == "done":
        if not job.total or job.completed != job.total:
            return 409, {}
        client().head_object(Bucket=settings.OBJECT_BUCKET, Key=result_key(job))
        job.state = job.State.DONE
    elif action == "failed":
        job.state = job.State.FAILED
    elif action != "heartbeat":
        return 400, {}
    job.expires = now + timedelta(minutes=5)
    job.save()
    return 200, response
