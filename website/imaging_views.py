import asyncio
import hashlib
import json
import re
import secrets
from datetime import timedelta
from uuid import UUID

import httpx
from asgiref.sync import sync_to_async
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.shortcuts import aget_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import get_language, override
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from imaging.workshop_ml import profile_summary
from imaging.workshop_ml.descriptors import ANNOTATIONS, AUDIENCES, descriptors

from . import compute, jobs, storage, workspace_search
from .forms import JobArchiveForm, LocalTrainingForm
from .models import ComputeNode, ImagingJob, PresenterPreference

MAX_ARTICLE_BYTES = 24 * 1024**2


async def require_owner(request):
    if (await request.auser()).pk != request.tenant.owner_id:
        raise PermissionDenied


async def recent_jobs(hospital):
    result = []
    async for job in ImagingJob.objects.filter(hospital=hospital).order_by("-created")[:50]:
        progress = job.progress_snapshot
        device = (
            job.get_compute_preference_display()
            if progress["state"] == ImagingJob.State.QUEUED
            else job.device
        )
        result.append(
            {
                **progress,
                "id": str(job.pk),
                "task": job.get_task_display(),
                "attempt": job.attempt,
                "resource_label": resource_label(device, progress["resources"]),
                "download": reverse("website:result", args=[job.pk]) if job.state == "done" else "",
            }
        )
    return result


def resource_label(device, values):
    text = _("Device %(device)s") % {"device": device} if device else ""
    if not values:
        return text
    text = (text + " · " if text else "") + _("Elapsed %(wall)s s · CPU %(cpu)s%%") % {
        "wall": values["wall_seconds"],
        "cpu": values["cpu_percent"],
    }
    if "peak_rss_mib" in values:
        text += " · " + _("Peak RAM %(memory)s MiB") % {"memory": values["peak_rss_mib"]}
    if {"disk_used_gib", "disk_free_gib", "disk_total_gib"} <= values.keys():
        text += " · " + _("Disk used %(used)s / %(total)s GiB · free %(free)s GiB") % {
            "used": values["disk_used_gib"],
            "free": values["disk_free_gib"],
            "total": values["disk_total_gib"],
        }
    if "io_read_mib" in values and "io_write_mib" in values:
        text += " · " + _("I/O read %(read)s / written %(written)s MiB") % {
            "read": values["io_read_mib"],
            "written": values["io_write_mib"],
        }
    if "network_received_bytes" in values and "network_sent_bytes" in values:
        text += " · " + _("Network received %(rx)s / sent %(tx)s bytes") % {
            "rx": values["network_received_bytes"],
            "tx": values["network_sent_bytes"],
        }
    if "accelerator_peak_mib" in values:
        text += " · " + _("Peak accelerator memory %(peak)s MiB") % {
            "peak": values["accelerator_peak_mib"]
        }
    if "accelerator_device_percent" in values:
        text += " · " + _("Device utilization %(value)s%%") % {
            "value": values["accelerator_device_percent"]
        }
    return text


def available_tasks(tenant):
    if tenant.parent_hospital_id and not settings.WORKER_TOKENS.get(tenant.schema_name):
        return [
            choice
            for choice in ImagingJob.Task.choices
            if choice[0] not in {ImagingJob.Task.FEDERATED, ImagingJob.Task.TRAIN_COUNTER}
        ]
    return ImagingJob.Task.choices


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
async def workshop(request):
    await require_owner(request)
    error = ""
    if request.method == "POST":
        try:
            await sync_to_async(submit)(request)
            return redirect("website:workshop")
        except ValidationError as exc:
            error = exc.messages[0]
        except ValueError:
            error = _("Paramètres de traitement invalides.")
        except BotoCoreError, ClientError:
            error = _("Stockage indisponible. Réessayez le transfert.")
    tasks = available_tasks(request.tenant)
    selected_task = (request.POST if request.method == "POST" else request.GET).get("task")
    if selected_task not in dict(tasks):
        selected_task = ImagingJob.Task.SEGMENT
    uses_uploads = selected_task in (ImagingJob.Task.COUNT, ImagingJob.Task.SEGMENT)
    return await sync_to_async(render)(
        request,
        "website/workshop.html",
        {
            "jobs": await recent_jobs(request.tenant),
            "capacity": await sync_to_async(compute.capacity)(request.tenant),
            "compute_choices": ImagingJob.Compute.choices,
            "tasks": tasks,
            "selected_task": selected_task,
            "submitted": request.POST,
            "reselect_files": uses_uploads and bool(request.FILES),
            "error": error,
            "encoders": ENCODERS,
            "decoders": DECODERS,
            "orthanc": request.tenant.schema_name in settings.ORTHANC_TENANTS,
            "study": settings.FEDERATION_STUDY if ImagingJob.Task.FEDERATED in dict(tasks) else "",
        },
        status=400 if error else 200,
    )


ENCODERS = ("resnet18", "resnet34", "efficientnet_b0")
DECODERS = ("unet", "fpn")


@login_required
@never_cache
@require_GET
def job_archive(request):
    if request.user.pk != request.tenant.owner_id:
        raise PermissionDenied
    form = JobArchiveForm(request.GET)
    page = None
    if form.is_valid():
        records = (
            ImagingJob.objects.filter(hospital=request.tenant)
            .only("task", "state", "created", "aggregate")
            .annotate(
                waiting=ImagingJob.waiting_for_worker(timezone.now()),
                has_card=Q(state__in=[ImagingJob.State.DONE, ImagingJob.State.QUARANTINE])
                & ~Q(review={}),
            )
            .order_by("-created", "-pk")
        )
        if job := form.cleaned_data["job"]:
            records = records.filter(pk=job)
        if task := form.cleaned_data["task"]:
            if task == "aggregate":
                records = records.filter(aggregate=True)
            else:
                records = records.filter(task=task, aggregate=False)
        if state := form.cleaned_data["state"]:
            if state == ImagingJob.State.QUEUED:
                records = records.filter(waiting=True)
            else:
                records = records.filter(state=state, waiting=False)
        page = Paginator(records, 50).get_page(request.GET.get("page"))
    return render(
        request,
        "website/job_archive.html",
        {"form": form, "page": page},
        status=400 if form.errors else 200,
    )


def submit(request):
    task = request.POST.get("task")
    preference = request.POST.get("compute_preference", ImagingJob.Compute.AUTO)
    if preference not in ImagingJob.Compute.values or (
        task == ImagingJob.Task.COUNT and preference not in {"auto", "cpu"}
    ):
        raise ValidationError(_("Choose a supported training device."))
    if request.POST.get("orthanc_id") and task != ImagingJob.Task.COUNT:
        raise ValidationError(_("Choose a valid Orthanc instance or series for counting."))
    epochs = int(request.POST.get("epochs", "1"))
    encoder = request.POST.get("encoder", "resnet18")
    decoder = request.POST.get("decoder", "unet")
    if (
        task not in dict(available_tasks(request.tenant))
        or not 1 <= epochs <= 100
        or (encoder not in ENCODERS or decoder not in DECODERS)
    ):
        raise ValueError
    if task == ImagingJob.Task.TRAIN_COUNTER:
        form = LocalTrainingForm(request.POST)
        if request.FILES or not form.is_valid():
            raise ValidationError(
                _("Indiquez le jeu de données annoté sur le serveur de votre établissement.")
            )
        ImagingJob.objects.create(
            hospital=request.tenant,
            task=task,
            dataset=form.cleaned_data["dataset"],
            compute_preference=preference,
            epochs=epochs,
            state=ImagingJob.State.QUEUED,
        )
        return
    if task == ImagingJob.Task.FEDERATED:
        if request.FILES or (encoder, decoder) != ("resnet18", "unet"):
            raise ValidationError(
                _("L’étude fédérée utilise les images locales et le modèle resnet18 / unet.")
            )
        ImagingJob.objects.create(
            hospital=request.tenant,
            task=task,
            epochs=epochs,
            compute_preference=preference,
            encoder=encoder,
            decoder=decoder,
            study=settings.FEDERATION_STUDY,
            state=ImagingJob.State.QUEUED,
        )
        return
    if reference := request.POST.get("orthanc_id", "").strip():
        resource = request.POST.get("orthanc_resource", "instance")
        if (
            task != ImagingJob.Task.COUNT
            or request.FILES
            or request.tenant.schema_name not in settings.ORTHANC_TENANTS
            or resource not in {"instance", "series"}
            or not re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{8}){4}", reference)
        ):
            raise ValidationError(_("Choose a valid Orthanc instance or series for counting."))
        descriptor = ContentFile(json.dumps({"resource": resource, "id": reference}).encode())
        job = ImagingJob.objects.create(hospital=request.tenant, task=task, dataset="orthanc")
        storage.upload(
            job,
            [((descriptor, ".json"), None)],
            actor=f"user:{request.user.pk}@{request.tenant.pk}",
        )
        return
    pairs = storage.pair_uploads(
        request.FILES.getlist("images"),
        request.FILES.getlist("masks"),
        task == ImagingJob.Task.SEGMENT,
    )
    job = ImagingJob.objects.create(
        hospital=request.tenant,
        task=task,
        epochs=epochs,
        encoder=encoder,
        decoder=decoder,
        compute_preference=preference,
    )
    storage.upload(job, pairs, actor=f"user:{request.user.pk}@{request.tenant.pk}")


@login_required
@never_cache
@require_GET
async def progress(request):
    await require_owner(request)
    payload = {"jobs": await recent_jobs(request.tenant)}
    if request.GET.get("capacity") == "1":
        payload["capacity"] = await sync_to_async(compute.capacity)(request.tenant)
    return JsonResponse(payload)


@login_required
@never_cache
@require_GET
async def result(request, pk):
    await require_owner(request)
    job = await aget_object_or_404(ImagingJob, pk=pk, hospital=request.tenant, state="done")
    key = storage.result_key(job) if job.task == job.Task.COUNT else storage.checkpoint_key(job)
    return await stream_result(
        key, job.pk, f"user:{(await request.auser()).pk}@{request.tenant.pk}"
    )


async def stream_result(key, job_id, actor):
    obj = await asyncio.to_thread(
        lambda: storage.client(actor).get_object(Bucket=settings.OBJECT_BUCKET, Key=key)
    )
    body = obj["Body"]

    async def chunks():
        try:
            while chunk := await asyncio.to_thread(body.read, 1024 * 1024):
                yield chunk
        finally:
            await asyncio.to_thread(body.close)

    response = StreamingHttpResponse(chunks(), content_type="application/octet-stream")
    response["Content-Disposition"] = f'attachment; filename="{job_id}.{key.rsplit(".", 1)[1]}"'
    return response


def require_worker(request):
    token = settings.WORKER_TOKENS.get(request.tenant.schema_name)
    if not token or not secrets.compare_digest(
        request.headers.get("Authorization", "").encode(), f"Bearer {token}".encode()
    ):
        raise PermissionDenied


@never_cache
@require_GET
async def worker_status(request):
    require_worker(request)
    node = request.GET.get("node", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", node):
        return JsonResponse({}, status=400)
    online = await ComputeNode.objects.filter(
        tenant=request.tenant, name=node, last_seen__gte=timezone.now() - timedelta(minutes=2)
    ).aexists()
    return JsonResponse({"schema": request.tenant.schema_name, "node": node, "online": online})


@csrf_exempt
@never_cache
@require_POST
async def worker(request, pk=None):
    require_worker(request)
    try:
        if len(request.body) > 32768:
            raise ValueError
        data = json.loads(request.body or b"{}")
        if not isinstance(data, dict):
            raise ValueError
        if pk is None:
            if "node" in data or "devices" in data:
                report = data
            elif set(data) <= {"action", "lease"}:
                report = None
            else:
                raise ValueError
            return JsonResponse({"job": await sync_to_async(jobs.claim)(request.tenant, report)})
    except ValueError, UnicodeError, RecursionError:
        return JsonResponse({}, status=400)
    status, payload = await sync_to_async(jobs.update)(request.tenant, pk, data)
    return JsonResponse(payload, status=status)


@login_required
@never_cache
@require_GET
async def literature_pdf(request, digest):
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise Http404
    async with httpx.AsyncClient(timeout=45, trust_env=False) as session:
        try:
            async with session.stream(
                "GET", f"{settings.KNOWLEDGE_URL}/articles/{digest}.pdf"
            ) as upstream:
                if upstream.status_code == 404:
                    raise Http404
                upstream.raise_for_status()
                body = bytearray()
                async for part in upstream.aiter_bytes():
                    if len(body) + len(part) > MAX_ARTICLE_BYTES:
                        return HttpResponse(status=502)
                    body.extend(part)
        except httpx.HTTPError:
            return HttpResponse(status=503)
    if not body.startswith(b"%PDF-") or hashlib.sha256(body).hexdigest() != digest:
        return HttpResponse(status=502)
    response = HttpResponse(bytes(body), content_type="application/pdf")
    disposition = "inline" if request.GET.get("view") == "1" else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{digest}.pdf"'
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "sandbox"
    return response


@login_required
@require_POST
async def presenter_preference(request):
    avatar = request.POST.get("avatar")
    if avatar not in PresenterPreference.Avatar.values:
        return HttpResponse(status=400)
    await PresenterPreference.objects.aupdate_or_create(
        tenant=request.tenant, user=await request.auser(), defaults={"avatar": avatar}
    )
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"avatar": avatar})
    return redirect("website:evidence")


def generation_pending(answer):
    # A methods guide can still be loading when the fallback has no models to rank.
    return (
        answer.get("generation_status") == "warming"
        or answer.get("cag_status") == "warming"
        or answer.get("pdf_synthesis", {}).get("status") == "warming"
    )


def partition_display(profile):
    if not profile or "partitions" not in profile:
        return None
    labels = {"train": _("Training"), "validation": _("Validation"), "test": _("Test")}
    partitions, overlaps = profile["partitions"], profile["overlaps"]
    pairs = []
    for a, b in profile_summary.partition_pairs(partitions):
        comparable = partitions[a]["patients"] and partitions[b]["patients"]
        count = overlaps[f"{a}_{b}"] if comparable else None
        pairs.append((labels[a], labels[b], count))
    return {
        "rows": [(label, partitions[name]) for name, label in labels.items() if name in partitions],
        "pairs": pairs,
        "has_comparable_pairs": any(count is not None for _, _, count in pairs),
        "has_missing": any(row["missing"] for row in partitions.values()),
        "has_overlap": any(overlaps.values()),
    }


def read_input_profile(files):
    if set(files) != {"profile"} or len(files.getlist("profile")) != 1:
        raise ValidationError(_("Choose a single aggregate JSON profile file."))
    upload = files["profile"]
    limit = profile_summary.MAX_PROFILE_BYTES
    if upload.size is None or upload.size > limit:
        raise ValidationError(
            _("Choose a profile no larger than %(limit)d bytes.") % {"limit": limit}
        )
    try:
        return profile_summary.decode(upload.read(limit + 1))
    except ValueError, RecursionError:
        raise ValidationError(
            _(
                "Choose a valid version 1 or 2 aggregate JSON profile generated by the local profiling tool."
            )
        ) from None


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
@sensitive_post_parameters("private_query", "q")
async def evidence(request):
    answer, error = None, ""
    field_errors = {}
    status = 200
    workspace_answer = None
    selected = None
    submitted = {}
    profile = None
    profile_coverage = None
    user = await request.auser()
    bases = [
        b
        async for b in workspace_search.visible_bases(request.tenant, user).only(
            "id", "name", "scope"
        )
    ]
    data = request.POST if request.method == "POST" else request.GET
    inspect_only = request.method == "POST" and data.get("intent") == "inspect"
    if data or request.method == "POST":
        params = {k: v for k, v in data.items() if k != "csrfmiddlewaretoken"}
        try:
            if any(len(values) != 1 for _, values in data.lists()):
                raise ValueError
            if "intent" in params:
                if not inspect_only:
                    raise ValueError
                del params["intent"]
            # Django treats a multipart upload with filename="" as an empty text field.
            if (
                request.method == "POST"
                and params.get("profile") == ""
                and "profile" not in request.FILES
            ):
                del params["profile"]
            base_id = params.pop("base", "")
            private_query = params.pop("private_query", "").strip()
            structured_fields = ("goal", "format", "annotations", "audience")
            if inspect_only:
                for key in ("q", "model", "public_query"):
                    params.pop(key, None)
            elif base_id or private_query:
                if request.method != "POST":
                    raise ValueError
                params = {k: v for k, v in params.items() if k in structured_fields}
            if base_id:
                selected = UUID(base_id)
                if all(base.pk != selected for base in bases):
                    raise Http404
            params["lang"] = get_language() or "fr"
            if "data_status" in params:
                raise ValueError
            validated = descriptors(params)
            submitted = {k: validated[k] for k in structured_fields}
            submitted["base"] = str(selected) if selected else ""
            if not inspect_only and (selected or private_query):
                if not selected:
                    message = (
                        _("Select a knowledge base, then re-enter your private question.")
                        if bases
                        else _(
                            "You do not have access to a private knowledge base here. "
                            "Submit the search again to use the public catalogue."
                        )
                    )
                    raise ValidationError(message, code="base")
                if not private_query:
                    raise ValidationError(
                        _("Enter a private question for the selected knowledge base."),
                        code="private_query",
                    )
                if len(private_query) > 160:
                    raise ValidationError(
                        _(
                            "Shorten your private question to 160 characters or fewer and enter it again."
                        ),
                        code="private_query",
                    )
            if request.FILES or inspect_only:
                if not request.FILES:
                    raise ValidationError(_("Choose an aggregate JSON profile to check."))
                profile = read_input_profile(request.FILES)
                result, profile_coverage = profile_summary.assess_with_coverage(
                    profile, validated["goal"]
                )
                params.update(result)
            if not inspect_only:
                submitted = {**params, "base": str(selected) if selected else ""}
        except ValidationError as failure:
            field = failure.code or "profile"
            message = failure.messages[0]
            if field in {"base", "private_query"} and "profile" in request.FILES:
                message += " " + _("Select the profile file again to include it in the search.")
            elif field == "profile" and selected and not inspect_only:
                message += " " + _("Enter a private question for the selected knowledge base.")
            field_errors[field] = message
            status = 400
        except ValueError, RecursionError:
            error, status = _("Use research descriptors without personal identifiers."), 400
        if status == 200 and not inspect_only:
            try:
                async with httpx.AsyncClient(timeout=45, trust_env=False) as session:
                    response = await session.post(
                        f"{settings.KNOWLEDGE_URL}/recommend",
                        json=params,
                        headers={"Prefer": "respond-async"},
                    )
                    response.raise_for_status()
                    result = response.json()
                    if not isinstance(result, dict):
                        raise ValueError("Expected a recommendation object")
                    answer = result
            except httpx.RequestError:
                status = 503
            except httpx.HTTPStatusError as failure:
                status = 503 if failure.response.is_server_error else 502
            except ValueError, RecursionError:
                status = 502
            if status != 200:
                error = _("Le catalogue est temporairement indisponible.")
            if selected:
                try:
                    workspace_answer = await sync_to_async(workspace_search.retrieve)(
                        request.tenant, user, selected, private_query
                    )
                    status = 200
                except workspace_search.SourceUnavailable:
                    error, status = _("The institutional source could not be verified."), 503
    return await sync_to_async(render)(
        request,
        "website/evidence.html",
        {
            "answer": answer,
            "generation_ticket": signing.dumps(
                [str(request.tenant.pk), str(user.pk), params],
                salt="research-generation",
                compress=True,
            )
            if answer and generation_pending(answer)
            else "",
            "error": error,
            "field_errors": field_errors,
            "profile_limit": profile_summary.MAX_PROFILE_BYTES,
            "bases": bases,
            "workspace_answer": workspace_answer,
            "annotation_choices": ANNOTATIONS.items(),
            "avatars": PresenterPreference.Avatar.choices,
            "avatar": await PresenterPreference.objects.filter(tenant=request.tenant, user=user)
            .values_list("avatar", flat=True)
            .afirst()
            or PresenterPreference.Avatar.NORA,
            "audience_choices": AUDIENCES.items(),
            "submitted": submitted,
            "input_profile": profile,
            "profile_inspected": inspect_only and profile is not None,
            "partition_audit": partition_display(profile),
            "profile_coverage": profile_coverage,
            "language_next": request.path,
        },
        status=status,
    )


@login_required
@never_cache
@require_POST
@sensitive_post_parameters("ticket")
async def resume_generation(request):
    try:
        tenant_id, user_id, params = signing.loads(
            request.POST.get("ticket", ""), salt="research-generation", max_age=300
        )
    except signing.BadSignature:
        raise PermissionDenied from None
    if tenant_id != str(request.tenant.pk) or user_id != str((await request.auser()).pk):
        raise PermissionDenied
    try:
        async with httpx.AsyncClient(timeout=45, trust_env=False) as session:
            state = await session.get(f"{settings.KNOWLEDGE_URL}/generation/status", timeout=3)
            state.raise_for_status()
            status = state.json()["status"]
            if status == "warming":
                return HttpResponse(status=202, headers={"Retry-After": "3"})
            if status != "ready":
                return HttpResponse(status=503)
            reply = await session.post(
                f"{settings.KNOWLEDGE_URL}/recommend",
                json=params,
                headers={"Prefer": "respond-async"},
            )
            reply.raise_for_status()
            answer = reply.json()
            if not isinstance(answer, dict) or "generation_status" not in answer:
                return HttpResponse(status=503)
            if generation_pending(answer):
                return HttpResponse(status=202, headers={"Retry-After": "3"})
    except httpx.HTTPError, KeyError, TypeError, ValueError, RecursionError:
        return HttpResponse(status=503)
    with override(params["lang"]):
        response = await sync_to_async(render)(
            request, "website/evidence_public.html", {"answer": answer, "submitted": params}
        )
    response["Content-Language"] = params["lang"]
    return response
