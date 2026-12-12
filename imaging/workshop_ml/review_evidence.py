"""Validate the evidence an evaluator submits to the coordinator and portal."""

import re
import sys
from collections import defaultdict
from typing import NamedTuple

DEVICE_SCORE = re.compile(r"([A-Za-z0-9_-]{1,80})\.(dice|mae|recall)\.(reference|candidate)")


def training_fields(task, *, aggregate):
    """Names of job settings used for local training in this operation."""
    if aggregate:
        return ()
    if task in {"segment", "federated"}:
        return ("epochs", "encoder", "decoder")
    if task == "train_counter":
        return ("epochs",)
    return ()


def valid_warnings(warnings, required_metrics):
    allowed = {*required_metrics, *(f"three_sites.{metric}" for metric in required_metrics)}
    return (
        isinstance(warnings, list)
        and all(isinstance(vote, str) and vote in allowed for vote in warnings)
        and warnings == sorted(set(warnings))
    )


class HoldoutVote(NamedTuple):
    code: str
    sites: list[str]

    @property
    def metric(self):
        return self.code.removeprefix("three_sites.")

    @property
    def quorum(self):
        return 3 if self.code.startswith("three_sites.") else 2

    @property
    def confirmed(self):
        return len(self.sites) >= self.quorum


def holdout_votes(sites):
    """Count each site's recorded warning once per rule for this candidate."""
    voters: dict[str, list[str]] = defaultdict(list)
    for site, entry in sorted(sites.items()):
        for code in set(entry.get("holdout_warnings", ())):
            voters[code].append(site)
    return [HoldoutVote(code, voters[code]) for code in sorted(voters)]


def corroborated_metrics(sites):
    return {vote.code for vote in holdout_votes(sites) if vote.confirmed}


def record_corroboration(sites):
    corroborated = corroborated_metrics(sites)
    for entry in sites.values():
        for metric in entry.get("holdout_warnings", ()):
            reason = f"corroborated.{metric}"
            if metric in corroborated and reason not in entry["reasons"]:
                entry["reasons"].append(reason)


def release_decision(sites):
    if any(site["reasons"] for site in sites.values()) or corroborated_metrics(sites):
        return "quarantine"
    return "approved"


def valid_policy_digest(digest):
    return isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest) is not None


def valid_site(entry, required_metrics):
    if not isinstance(entry, dict) or not isinstance(entry.get("reasons"), list):
        return False
    if not valid_warnings(entry.get("holdout_warnings", []), required_metrics):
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
    if not valid_policy_digest(entry.get("policy_digest")) or "relative_update" not in measures:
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
