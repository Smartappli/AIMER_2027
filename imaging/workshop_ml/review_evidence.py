"""Validate the evidence an evaluator submits to the coordinator and portal."""

import re
import sys

DEVICE_SCORE = re.compile(r"([A-Za-z0-9_-]{1,80})\.(dice|mae|recall)\.(reference|candidate)")


def release_decision(sites):
    return "quarantine" if any(site["reasons"] for site in sites.values()) else "approved"


def valid_site(entry, required_metrics):
    if not isinstance(entry, dict) or not isinstance(entry.get("reasons"), list):
        return False
    measures = entry.get("metrics")
    if not isinstance(measures, dict):
        return False
    devices = set()
    for key, value in measures.items():
        if (
            not isinstance(key, str)
            or type(value) not in (int, float)
            or not 0 <= value <= sys.float_info.max
        ):
            return False
        if key == "relative_update" or (key == "class_shift" and value <= 1):
            continue
        score = DEVICE_SCORE.fullmatch(key)
        if not score or score[2] not in required_metrics or (score[2] != "mae" and value > 1):
            return False
        devices.add(score[1])
    if entry["reasons"]:
        return all(
            isinstance(s, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,120}", s)
            for s in entry["reasons"]
        )
    digest = entry.get("policy_digest")
    if (
        not isinstance(digest, str)
        or not re.fullmatch("[0-9a-f]{64}", digest)
        or "relative_update" not in measures
    ):
        return False
    return bool(devices) and all(
        f"{device}.{metric}.{kind}" in measures
        for device in devices
        for metric in required_metrics
        for kind in ("reference", "candidate")
    )


def has_provenance(entry):
    version = entry.get("data_version")
    return (
        isinstance(version, str)
        and bool(re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", version))
        and "class_shift" in entry["metrics"]
    )
