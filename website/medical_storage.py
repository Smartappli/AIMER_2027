"""Authenticated object capabilities and streaming encrypted RustFS operations."""

import asyncio
import hashlib
from contextlib import closing
from tempfile import TemporaryFile

from botocore.exceptions import BotoCoreError, ClientError
from cryptography.exceptions import InvalidTag
from django.conf import settings
from django.core import signing
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpResponse, StreamingHttpResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from . import envelope
from .models import RecordAccess

SALT = "aimer.medical-capability.v1"
ROUTE = "/api/v1/medical-objects/"


def credential():
    if len(settings.MEDICAL_GATEWAY_SECRET) < 32 or settings.MEDICAL_GATEWAY_SECRET in (
        settings.SECRET_KEY,
        settings.MODEL_REVIEW_TOKEN,
        *settings.WORKER_TOKENS.values(),
    ):
        raise ImproperlyConfigured(
            "Set a dedicated medical gateway secret of at least 32 characters"
        )
    return settings.MEDICAL_GATEWAY_SECRET


def audit(key, actor, action, outcome):
    tenant, _ = envelope.identity(key)
    RecordAccess.objects.create(
        institution=tenant,
        object_digest=hashlib.sha256(key.encode()).hexdigest(),
        actor=actor,
        operation=action,
        outcome=outcome,
    )


class MedicalStorage:
    def __init__(self, raw, actor):
        self.raw = raw
        self.actor = actor

    def head_bucket(self, **params):
        return self.raw.head_bucket(**params)

    def create_bucket(self, **params):
        return self.raw.create_bucket(**params)

    def head_object(self, **params):
        return self.raw.head_object(**params)

    def delete_objects(self, **params):
        return self.raw.delete_objects(**params)

    def copy_object(self, *, Bucket, Key, CopySource):
        if Bucket != CopySource["Bucket"] or envelope.identity(Key) != envelope.identity(
            CopySource["Key"]
        ):
            raise ValueError("A frozen checkpoint must belong to the same attempt")
        return self.raw.copy_object(Bucket=Bucket, Key=Key, CopySource=CopySource)

    def generate_presigned_url(self, method, *, Params, ExpiresIn):
        verbs = {"get_object": "GET", "put_object": "PUT"}
        if Params["Bucket"] != settings.OBJECT_BUCKET:
            raise ValueError("Unknown medical bucket")
        envelope.identity(Params["Key"])
        grant = signing.dumps(
            [verbs[method], Params["Key"], self.actor], key=credential(), salt=SALT
        )
        return settings.MEDICAL_GATEWAY_URL.rstrip("/") + ROUTE + "#aimer=" + grant

    def upload_fileobj(self, source, bucket, key):
        try:
            with TemporaryFile() as sealed:
                envelope.seal(key, source, sealed)
                sealed.seek(0)
                self.raw.upload_fileobj(sealed, bucket, key)
        except Exception:
            audit(key, self.actor, "write", "failed")
            raise
        audit(key, self.actor, "write", "stored")

    def get_object(self, *, Bucket, Key):
        plain = TemporaryFile()
        try:
            with closing(self.raw.get_object(Bucket=Bucket, Key=Key)["Body"]) as source:
                envelope.unseal(Key, source, plain)
            plain.seek(0)
            audit(Key, self.actor, "read", "verified")
        except Exception:
            plain.close()
            audit(Key, self.actor, "read", "failed")
            raise
        return {"Body": plain}


@csrf_exempt
@never_cache
@require_http_methods(["PUT", "GET"])
def gateway(request):
    from .storage import client

    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme != "AIMER-Object":
        return HttpResponse(status=403)
    try:
        method, key, actor = signing.loads(
            token, key=credential(), salt=SALT, max_age=3600, fallback_keys=[]
        )
    except signing.BadSignature:
        return HttpResponse(status=403)
    if method != request.method:
        audit(key, actor, request.method.lower(), "denied")
        return HttpResponse(status=403)
    objects = client(actor)
    try:
        if method == "PUT":
            objects.upload_fileobj(request, settings.OBJECT_BUCKET, key)
            return HttpResponse(status=204)
        body = objects.get_object(Bucket=settings.OBJECT_BUCKET, Key=key)["Body"]
    except (
        ValueError,
        KeyError,
        InvalidTag,
        OSError,
        BotoCoreError,
        ClientError,
        ImproperlyConfigured,
    ):
        return HttpResponse(status=503)

    async def stream():
        try:
            while chunk := await asyncio.to_thread(body.read, envelope.CHUNK):
                yield chunk
        finally:
            body.close()

    return StreamingHttpResponse(stream(), content_type="application/octet-stream")
