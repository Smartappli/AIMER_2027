import sys
from datetime import timedelta
from uuid import uuid4

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from .models import ImagingJob, StudySite
from .storage import assignment, client, result_key, share_checkpoint, signed


def worker_scope(hospital):
    # Federated jobs read a local dataset mounted for one specific tenant.
    # Uploaded images can be processed by that tenant or its hospital's worker.
    return Q(hospital=hospital) | (
        Q(hospital__parent_hospital=hospital, dataset="", model_study__isnull=True)
        & ~Q(task=ImagingJob.Task.FEDERATED)
    )


def eligible_models():
    pending = ImagingJob.objects.filter(
        model_study_id=OuterRef("model_study_id"), iteration=OuterRef("iteration"), aggregate=False
    ).exclude(state=ImagingJob.State.DONE)
    return ImagingJob.objects.filter(
        Q(parent_model__isnull=True) | Q(parent_model__state=ImagingJob.State.DONE)
    ).filter(Q(aggregate=False) | ~Exists(pending))


@transaction.atomic
def claim(hospital):
    now = timezone.now()
    candidates = (
        eligible_models()
        .select_for_update(skip_locked=True, of=("self",))
        .filter(worker_scope(hospital))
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
    job.resources = {}
    job.state = job.State.RUNNING
    job.expires = now + timedelta(minutes=5)
    job.save()
    return assignment(job, actor=f"worker:{hospital.schema_name}")


@transaction.atomic
def update(hospital, pk, data):
    from django.conf import settings

    now = timezone.now()
    action = data.get("action")
    job = (
        ImagingJob.objects.select_for_update(of=("self",))
        .filter(worker_scope(hospital), pk=pk, state=ImagingJob.State.RUNNING, expires__gt=now)
        .first()
    )
    if not job or str(job.lease) != data.get("lease"):
        return 409, {}
    if "resources" in data:
        sample = data["resources"]
        keys = {
            "cpu_percent",
            "wall_seconds",
            "cpu_seconds",
            "rss_mib",
            "peak_rss_mib",
            "disk_total_gib",
            "disk_used_gib",
            "disk_free_gib",
            "io_read_mib",
            "io_write_mib",
            "network_received_bytes",
            "network_sent_bytes",
        }
        if (
            not isinstance(sample, dict)
            or not {"wall_seconds", "cpu_seconds", "cpu_percent"} <= sample.keys() <= keys
            or any(
                type(v) not in (int, float) or not 0 <= v <= sys.float_info.max
                for v in sample.values()
            )
            or sample.get("peak_rss_mib", 0) < sample.get("rss_mib", 0)
            or any(
                type(sample[key]) is not int
                for key in ("network_received_bytes", "network_sent_bytes")
                if key in sample
            )
        ):
            return 400, {}
        if sample["wall_seconds"] >= job.resources.get("wall_seconds", 0):
            merged = {**job.resources, **sample}
            # A heartbeat and a progress update can arrive with the same rounded time.
            for key in (
                "peak_rss_mib",
                "cpu_seconds",
                "io_read_mib",
                "io_write_mib",
                "network_received_bytes",
                "network_sent_bytes",
            ):
                if key in sample and key in job.resources:
                    merged[key] = max(sample[key], job.resources[key])
            job.resources = merged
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
        response["url"] = signed(
            client(f"worker:{hospital.schema_name}"), "put_object", result_key(job)
        )
    elif action == "done":
        if not job.total or job.completed != job.total:
            return 409, {}
        s3 = client()
        s3.head_object(Bucket=settings.OBJECT_BUCKET, Key=result_key(job))
        if job.task != ImagingJob.Task.COUNT:
            share_checkpoint(job, s3)
            job.state = job.State.REVIEW
        else:
            job.state = job.State.DONE
    elif action == "failed":
        job.state = job.State.FAILED
    elif action != "heartbeat":
        return 400, {}
    job.expires = now + timedelta(minutes=5)
    job.save()
    return 200, response


def advance_round(study, finished):
    """The caller holds the study lock. Advance only after every invited site has contributed."""
    sites = list(StudySite.objects.filter(study=study).select_related("job"))
    if finished.aggregate:
        if finished.iteration < study.rounds:
            for site in sites:
                previous = site.job
                if previous is None:
                    raise ValueError(
                        "A completed round requires a job for every participating site"
                    )
                if previous.iteration > finished.iteration:
                    continue
                site.job = ImagingJob.objects.create(
                    model_study=study,
                    study=str(study.pk),
                    parent_model=finished,
                    review_policy=finished.review_policy,
                    hospital_id=site.tenant_id,
                    task=previous.task,
                    dataset=previous.dataset,
                    epochs=previous.epochs,
                    encoder=previous.encoder,
                    decoder=previous.decoder,
                    iteration=finished.iteration + 1,
                    state=ImagingJob.State.QUEUED,
                )
                site.save(update_fields=["job"])
    elif all(
        site.job is not None
        and site.job.iteration == finished.iteration
        and site.job.state == ImagingJob.State.DONE
        for site in sites
    ):
        ImagingJob.objects.get_or_create(
            model_study=study,
            iteration=finished.iteration,
            aggregate=True,
            defaults={
                "study": str(study.pk),
                "parent_model": finished.parent_model,
                "review_policy": finished.review_policy,
                "hospital_id": study.seed.hospital_id,
                "task": finished.task,
                "encoder": finished.encoder,
                "decoder": finished.decoder,
                "state": ImagingJob.State.QUEUED,
            },
        )
