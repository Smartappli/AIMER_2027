"""Worker-reported hardware and reservations in the authenticated site's compute pool."""

import re
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from .models import ComputeNode, ImagingJob


def device_kind(device):
    if device == "cpu":
        return "cpu"
    if device.startswith(("npu:", "openvino:", "detected-npu:")):
        return "npu"
    return "gpu"


def validate_report(report):
    if not isinstance(report, dict) or set(report) != {"node", "devices"}:
        raise ValueError
    name, devices = report["node"], report["devices"]
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", name):
        raise ValueError
    if not isinstance(devices, list) or not 1 <= len(devices) <= 64:
        raise ValueError
    seen = set()
    for item in devices:
        if not isinstance(item, dict) or not {"id", "name"} <= item.keys() <= {
            "id",
            "name",
            "free_mib",
            "total_mib",
            "ready",
        }:
            raise ValueError
        key, label = item["id"], item["name"]
        if (
            not isinstance(key, str)
            or not re.fullmatch(
                r"cpu|mps|(?:cuda|xpu|npu|openvino|detected-gpu|detected-npu):(?:0|[1-9][0-9]?)",
                key,
            )
            or key in seen
            or not isinstance(label, str)
            or not label.strip()
            or len(label) > 96
            or not label.isprintable()
            or type(item.get("ready", True)) is not bool
        ):
            raise ValueError
        for field in ("free_mib", "total_mib"):
            if field in item and (type(item[field]) is not int or not 0 <= item[field] <= 2**40):
                raise ValueError
        if item.get("free_mib", 0) > item.get("total_mib", 2**40):
            raise ValueError
        seen.add(key)
    if "cpu" not in seen:
        raise ValueError
    return name, devices


def slots(devices, occupied):
    trainable = [d for d in devices if not d["id"].startswith(("openvino:", "detected-"))]
    available = sorted(
        (d for d in trainable if d.get("ready", True) and d["id"] not in occupied),
        key=lambda d: (-d.get("free_mib", 0), d["id"]),
    )
    result: dict[str, str] = {}
    for device in available:
        kind = device_kind(device["id"])
        result.setdefault(kind, device["id"])
        if kind != "cpu":
            result.setdefault("auto", device["id"])
    if len(trainable) == 1 and "cpu" in result:
        result["auto"] = "cpu"
    return result


def eligible_work(available):
    control = Q(aggregate=True) | Q(task=ImagingJob.Task.COUNT)
    match = ~control & Q(compute_preference__in=available)
    return match | control if "cpu" in available else match


def idle_accelerated_peer(node, now):
    busy = ImagingJob.objects.filter(
        worker_node__tenant_id=node.tenant_id, state=ImagingJob.State.RUNNING, expires__gt=now
    ).values("worker_node_id")
    peers = (
        ComputeNode.objects.filter(
            tenant_id=node.tenant_id, last_seen__gte=now - timedelta(minutes=2)
        )
        .exclude(pk=node.pk)
        .exclude(pk__in=busy)
    )
    return any(
        slots(devices, set()).get("auto") not in (None, "cpu")
        for devices in peers.values_list("devices", flat=True)
    )


def capacity(tenant):
    now = timezone.now()
    pools = [tenant.pk, tenant.parent_hospital_id]
    nodes = ComputeNode.objects.filter(tenant_id__in=pools).order_by("tenant_id", "name")
    occupied = set(
        ImagingJob.objects.filter(
            worker_node__tenant_id__in=pools, state=ImagingJob.State.RUNNING, expires__gt=now
        ).values_list("worker_node_id", "device")
    )
    rows = []
    for node in nodes:
        for d in node.devices:
            key = d["id"]
            if node.last_seen < now - timedelta(minutes=2):
                status = _("Offline")
            elif key.startswith("openvino:"):
                status = _("Inference only")
            elif key.startswith("detected-"):
                status = _("Driver detected, training runtime unavailable")
            elif (node.pk, key) in occupied:
                status = _("Busy")
            elif not d.get("ready", True):
                status = _("Insufficient free memory")
            else:
                status = _("Available")
            label = f"{node.name} · {d['name']} ({key}) · {status}"
            if node.tenant_id != tenant.pk:
                label += " · " + _("Shared institution worker")
            if "free_mib" in d and "total_mib" in d:
                label += " · " + _("%(free)s / %(total)s MiB free at last report") % {
                    "free": d["free_mib"],
                    "total": d["total_mib"],
                }
            rows.append(label)
    counts = ImagingJob.objects.filter(hospital=tenant).aggregate(
        queued=Count(
            "pk",
            filter=Q(state=ImagingJob.State.QUEUED)
            | Q(state=ImagingJob.State.RUNNING, expires__lte=now),
        ),
        running=Count("pk", filter=Q(state=ImagingJob.State.RUNNING, expires__gt=now)),
    )
    return {
        **counts,
        "summary": _("%(queued)s queued · %(running)s running") % counts,
        "devices": rows,
    }
