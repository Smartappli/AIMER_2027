"""Private RustFS objects. Keys are assigned by the server, never supplied by a browser."""

from pathlib import Path
from uuid import uuid4

import boto3
from botocore.config import Config
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

from imaging.workshop_ml.review_evidence import valid_sha256


def client(actor="service:portal"):
    from .medical_storage import MedicalStorage

    raw = boto3.client(
        "s3",
        endpoint_url=settings.OBJECT_ENDPOINT,
        region_name=settings.OBJECT_REGION,
        aws_access_key_id=settings.OBJECT_ACCESS_KEY,
        aws_secret_access_key=settings.OBJECT_SECRET_KEY,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=5,
            read_timeout=60,
        ),
    )
    return MedicalStorage(raw, actor)


def pair_uploads(images, masks, training):
    def index(files):
        indexed = {}
        for file in files:
            name = Path(file.name).name.lower()
            suffix = ".nii.gz" if name.endswith(".nii.gz") else Path(name).suffix
            stem = name.removesuffix(suffix)
            if (
                not stem
                or stem in indexed
                or not file.size
                or suffix not in {".png", ".tif", ".tiff", ".svs", ".dcm", ".nii", ".nii.gz"}
            ):
                raise ValidationError(
                    _("Fichier vide, format non pris en charge ou nom en double.")
                )
            indexed[stem] = (file, suffix)
        return indexed

    inputs, labels = index(images), index(masks)
    if (
        not inputs
        or len(inputs) > 64
        or (training and inputs.keys() != labels.keys())
        or (not training and labels)
    ):
        raise ValidationError(
            _("For segmentation, upload 1 to 64 images and one matching mask per image.")
            if training
            else _("For counting, upload 1 to 64 images without masks.")
        )
    return [(inputs[key], labels.get(key)) for key in sorted(inputs)]


def upload(job, pairs, actor="service:portal"):
    s3 = client(actor)
    prefix = f"hospitals/{job.hospital_id}/{job.pk}"
    keys = []
    manifest = []
    try:
        for image, mask in pairs:
            record = {}
            for role, item in (("image", image), ("mask", mask)):
                if item:
                    file, suffix = item
                    key = f"{prefix}/{uuid4().hex}{suffix}"
                    keys.append({"Key": key})
                    s3.upload_fileobj(file, settings.OBJECT_BUCKET, key)
                    record[role] = {"key": key, "suffix": suffix}
            manifest.append(record)
        job.inputs = manifest
        job.state = job.State.QUEUED
        job.save(update_fields=["inputs", "state"])
    except Exception:
        job.state = job.State.FAILED
        job.save(update_fields=["state"])
        if keys:
            s3.delete_objects(Bucket=settings.OBJECT_BUCKET, Delete={"Objects": keys})
        raise


def result_key(job):
    extension = "json" if job.task == job.Task.COUNT else "safetensors"
    return f"hospitals/{job.hospital_id}/{job.pk}/results/{job.lease}.{extension}"


def checkpoint_key(job):
    return f"hospitals/{job.hospital_id}/{job.pk}/checkpoints/{job.lease}.safetensors"


def share_checkpoint(job, s3):
    """Freeze this attempt in a key writable only by the portal. The caller locks the job."""
    if not job.checkpoint_shared:
        s3.copy_object(
            Bucket=settings.OBJECT_BUCKET,
            Key=checkpoint_key(job),
            CopySource={"Bucket": settings.OBJECT_BUCKET, "Key": result_key(job)},
        )
        job.checkpoint_shared = True
        job.save(update_fields=["checkpoint_shared"])


def signed(s3, method, key):
    return s3.generate_presigned_url(
        method, Params={"Bucket": settings.OBJECT_BUCKET, "Key": key}, ExpiresIn=3600
    )


def reviewed_checkpoint(s3, job):
    digest = job.review.get("digest")
    if job.review.get("decision") != "approved" or not valid_sha256(digest):
        return {"sha256": None, "url": ""}
    return {"sha256": digest, "url": signed(s3, "get_object", checkpoint_key(job))}


def assignment(job, actor=None):
    s3 = client(actor or f"worker:{(job.hospital.parent_hospital or job.hospital).schema_name}")
    return {
        "id": str(job.pk),
        "tenant_id": job.hospital_id,
        "tenant_schema": job.hospital.schema_name,
        "attempt": job.attempt,
        "device": job.device or "cpu",
        "lease": str(job.lease),
        "task": job.task,
        "epochs": job.epochs,
        "inputs": [
            {
                role: {"url": signed(s3, "get_object", item["key"]), "suffix": item["suffix"]}
                for role, item in record.items()
            }
            for record in job.inputs
        ],
        "encoder": job.encoder,
        "decoder": job.decoder,
        "study": job.study,
        "dataset": job.dataset,
        "contributions": [
            {
                "site": site_job.hospital.review_site,
                **reviewed_checkpoint(s3, site_job),
                "samples": site_job.review.get("samples"),
            }
            for site_job in job.model_study.training_jobs.filter(
                iteration=job.iteration, aggregate=False, state=job.State.DONE
            )
            .select_related("hospital")
            .order_by("hospital_id")
        ]
        if job.aggregate
        else [],
        "parent_model": (
            {
                "id": str(job.parent_model_id),
                **reviewed_checkpoint(s3, job.parent_model),
            }
            if job.parent_model_id
            else None
        ),
    }
