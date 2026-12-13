"""Synthetic exercises and owner-scoped evidence from completed three-hospital reviews."""

import json

from asgiref.sync import sync_to_async
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, JsonResponse
from django.shortcuts import aget_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_noop
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from imaging.workshop_ml.review_evidence import (
    DEVICE_SCORE,
    holdout_votes,
    training_fields,
    valid_sha256,
)

from .imaging_views import require_owner
from .models import ImagingJob

# Four annotated objects and a faint background artefact. Scores are illustrative.
FIELD = ((2, 2, 95, True), (5, 1, 84, True), (4, 4, 72, True), (1, 5, 36, True), (6, 5, 52, False))
HOSPITAL_DICE = (("Alpha", 91, 90), ("Beta", 88, 88), ("Gamma", 89, 76))
RUNS = (("A", "v1", 4, 10), ("B", "v1", 2, 10), ("C", "v2", 1, 8))
STEPS = ("count", "release", "benchmark")
REASON_LABELS = {
    "duplicate_holdout_image": gettext_noop(
        "The same image file appears more than once in the site's holdout."
    ),
    "update_norm": gettext_noop("The model update exceeded the site's limit."),
    "insufficient_reference": gettext_noop("The reference data were insufficient for evaluation."),
    "unverifiable": gettext_noop("The evaluator could not verify the evidence."),
}


def benchmark_comparison(runs):
    """Compare mean errors against A using only its protocol and nonempty runs."""
    baseline = next((row for row in runs if row[0] == "A"), None)
    results = []
    better = set()
    for name, protocol, error, count in runs:
        mean = error / count if count > 0 else None
        if not baseline or baseline[3] <= 0 or mean is None:
            reason = gettext_noop("Comparison unavailable")
        elif name == "A":
            reason = gettext_noop("Reference")
        elif protocol != baseline[1]:
            reason = gettext_noop("Different protocol")
        elif error * baseline[3] < baseline[2] * count:
            reason = gettext_noop("Lower error than A")
            better.add(name)
        else:
            reason = gettext_noop("No improvement over A")
        results.append((name, protocol, error, count, mean, reason))
    return results, better or {"none"}


@login_required
@never_cache
@require_GET
async def annotate(request):
    user = await request.auser()
    if not await request.tenant.user_set.filter(pk=user.pk).aexists():
        raise PermissionDenied
    return render(request, "website/annotate.html")


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
async def demo(request):
    user = await request.auser()
    if not await request.tenant.user_set.filter(pk=user.pk).aexists():
        raise PermissionDenied
    key = f"workshop_demo_{request.tenant.pk}_{user.pk}"
    stage = await request.session.aget(key, 0)
    threshold = request.POST.get("threshold", "60")
    threshold = int(threshold) if threshold in {"35", "50", "60", "80"} else 60
    detections = sum(score >= threshold for _, _, score, _ in FIELD)
    truth = sum(label for _, _, _, label in FIELD)
    missed = sum(label and score < threshold for _, _, score, label in FIELD)
    matched = truth - missed
    false = detections - matched
    changes = [(site, new - old, old - new > 5) for site, old, new in HOSPITAL_DICE]
    hold = any(veto for _, _, veto in changes)
    benchmark, improvements = benchmark_comparison(RUNS)
    feedback = None
    if request.method == "POST":
        if request.POST.get("action") == "reset":
            await request.session.aset(key, 0)
            return redirect("website:demo")
        if (
            stage < len(STEPS)
            and request.POST.get("step") == STEPS[stage]
            and "answer" in request.POST
        ):
            answers = {
                "count": {str(missed)},
                "release": {"hold" if hold else "share"},
                "benchmark": improvements,
            }
            feedback = request.POST["answer"] in answers[STEPS[stage]]
            if feedback:
                await request.session.aset(key, stage + 1)
                return redirect("website:demo")
    step = STEPS[stage] if stage < len(STEPS) else "complete"
    tiles = {(x, y): (score, label) for x, y, score, label in FIELD}
    field = [[tiles.get((x, y)) for x in range(8)] for y in range(7)]
    return await sync_to_async(render)(
        request,
        "website/demo.html",
        {
            "stage": stage,
            "step": step,
            "explain_release": step == "complete"
            or (step == "benchmark" and feedback is None)
            or (step == "release" and feedback is False),
            "explain_benchmark": step == "complete" or (step == "benchmark" and feedback is False),
            "field": field,
            "threshold": threshold,
            "thresholds": (35, 50, 60, 80),
            "detections": detections,
            "false": false,
            "truth": truth,
            "matched": matched,
            "precision": 100 * matched / detections if detections else None,
            "recall": 100 * matched / truth if truth else None,
            "compensating_errors": detections == truth and false > 0,
            "feedback": feedback,
            "hospital_scores": HOSPITAL_DICE,
            "changes": changes,
            "mean_change": sum(change for _, change, _ in changes) / len(changes),
            "hold": hold,
            "runs": RUNS,
            "benchmark": benchmark,
        },
    )


def comparisons(jobs):
    previous: dict[tuple, tuple[float, ImagingJob]] = {}
    rows = []
    for job in jobs:
        profile = "count" if job.task == job.Task.TRAIN_COUNTER else f"{job.decoder}-{job.encoder}"
        for site, review in sorted(job.review["sites"].items()):
            measures = review["metrics"]
            pairs = {(m[1], m[2]) for name in measures if (m := DEVICE_SCORE.fullmatch(name))}
            digest = review.get("policy_digest")
            for device, metric in sorted(pairs):
                reference = measures.get(f"{device}.{metric}.reference")
                value = measures.get(f"{device}.{metric}.candidate")
                prior = None
                if value is not None and valid_sha256(digest):
                    protocol = (profile, job.review_policy, site, digest, device, metric)
                    prior = previous.get(protocol)
                    previous[protocol] = value, job
                rows.append(
                    {
                        "job": job,
                        "profile": profile,
                        "site": site,
                        "device": device,
                        "metric": metric,
                        "value": value,
                        "reference": reference,
                        "reference_delta": value - reference
                        if value is not None and reference is not None
                        else None,
                        "previous_job": prior[1] if prior else None,
                        "delta": value - prior[0] if prior else None,
                    }
                )
    return list(reversed(rows))


def review_reasons(sites):
    for site, entry in sorted(sites.items()):
        for code in entry.get("reasons", ()):
            if code.startswith("regression."):
                label = gettext_noop("Performance on this device exceeded the permitted loss.")
            elif code.startswith("corroborated."):
                label = gettext_noop("The evaluator recorded a corroborated holdout warning.")
            else:
                label = REASON_LABELS.get(code, "")
            yield site, code, label


@login_required
@never_cache
@require_GET
async def history(request):
    await require_owner(request)
    jobs = [
        job
        async for job in ImagingJob.objects.filter(
            hospital=request.tenant, state__in=[ImagingJob.State.DONE, ImagingJob.State.QUARANTINE]
        )
        .exclude(review={})
        .order_by("created", "pk")
    ]
    cards = [
        (job, holdout_votes(job.review["sites"]), review_reasons(job.review["sites"]))
        for job in reversed(jobs)
    ]
    return await sync_to_async(render)(
        request, "website/history.html", {"rows": comparisons(jobs), "cards": cards}
    )


@login_required
@never_cache
@require_POST
async def acknowledge_quarantine(request, pk):
    await require_owner(request)
    user = await request.auser()
    jobs = ImagingJob.objects.filter(
        pk=pk,
        hospital=request.tenant,
        hospital__owner_id=user.pk,
        state=ImagingJob.State.QUARANTINE,
    ).exclude(review={})
    recorded = await jobs.filter(quarantine_acknowledged_at__isnull=True).aupdate(
        quarantine_acknowledged_at=timezone.now(), quarantine_acknowledged_by=user
    )
    if not recorded and not await jobs.aexists():
        raise Http404
    return redirect(reverse("website:history", fragment=f"review-{pk}"))


@login_required
@never_cache
@require_GET
async def card(request, pk):
    await require_owner(request)
    job = await aget_object_or_404(
        ImagingJob.objects.select_related("parent_model").exclude(review={}),
        pk=pk,
        hospital=request.tenant,
        state__in=[ImagingJob.State.DONE, ImagingJob.State.QUARANTINE],
    )
    report = job.review
    # Export an allowlist. Collection paths, annotations, images and bearer URLs are private.
    evidence = []
    for site, entry in sorted(report["sites"].items()):
        evidence.append(
            {
                k: entry[k]
                for k in ("metrics", "reasons", "holdout_warnings", "policy_digest", "data_version")
                if k in entry
            }
            | {"site": site}
        )
    properties = {
        "release decision": report["decision"],
        "operation": "aggregation" if job.aggregate else job.task,
    }
    for vote in holdout_votes(report["sites"]):
        properties[f"holdout.{vote.code}.votes"] = len(vote.sites)
        properties[f"holdout.{vote.code}.quorum"] = vote.quorum
    for field in training_fields(job.task, aggregate=job.aggregate):
        properties["configured local epochs" if field == "epochs" else field] = getattr(job, field)
    task_label = _("Agrégation") if job.aggregate else job.get_task_display()
    evidence_document = {
        "@type": "DigitalDocument",
        "encodingFormat": "application/json",
        "text": json.dumps(evidence, sort_keys=True),
    }
    if job.review_recorded_at is not None:
        evidence_document["dateCreated"] = job.review_recorded_at.isoformat()
    document = {
        "@context": {"@vocab": "https://schema.org/", "prov": "http://www.w3.org/ns/prov#"},
        "@type": "Dataset",
        "@id": "urn:sha256:" + report["digest"],
        "name": f"{task_label} · {job.pk}",
        "identifier": str(job.pk),
        "dateCreated": job.created.isoformat(),
        "version": report["digest"],
        "conditionsOfAccess": "Access controlled by the institution. Research use only.",
        "usageInfo": "Model and dataset reuse rights require separate institutional authorization.",
        "measurementTechnique": job.review_policy,
        "description": "Independent validation of a research checkpoint.",
        "variableMeasured": [
            {"@type": "PropertyValue", "propertyID": f"{entry['site']}.{name}", "value": value}
            for entry in evidence
            for name, value in entry["metrics"].items()
        ],
        "additionalProperty": [
            {"@type": "PropertyValue", "name": name, "value": value}
            for name, value in properties.items()
        ],
        "subjectOf": evidence_document,
    }
    parent = job.parent_model
    if parent and parent.review.get("digest"):
        document["prov:wasDerivedFrom"] = {"@id": "urn:sha256:" + parent.review["digest"]}
    return JsonResponse(document, content_type="application/ld+json")
