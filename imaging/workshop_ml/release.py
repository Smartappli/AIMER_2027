"""Review a frozen checkpoint before the portal can share it with another institution."""

import logging
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from .quality_audit import flush, record
from .quality_gate import assess
from .worker import download, download_reviewed

LOG = logging.getLogger(__name__)
QUEUE = "/api/v1/model-reviews/"


def poll(portal, files):
    response = portal.post(QUEUE + "claim/")
    response.raise_for_status()
    job = response.json()["job"]
    if job is None:
        return False
    context = {
        k: job[k]
        for k in (
            "id",
            "study",
            "attempt",
            "round",
            "profile",
            "policy",
            "origin",
            "aggregate",
            "dataset",
            "previous_policies",
        )
    }
    if "poisoning_profile" in job:
        context["poisoning_profile"] = job["poisoning_profile"]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        candidate = folder / "candidate"
        download(files, job["candidate"], candidate)
        parent = None
        if job["parent_model"] is not None:
            parent = folder / "parent"
            download_reviewed(files, job["parent_model"], parent)
        contributions = []
        for i, item in enumerate(job["contributions"]):
            path = folder / str(i)
            download_reviewed(files, item, path)
            contributions.append({"site": item["site"], "samples": item["samples"], "path": path})
        if job.get("task") == "federated" and os.environ.get("FHE_ROSTER"):
            from .secure_round import file_hash, release_receipt, roster

            try:
                report = release_receipt(context, candidate, folder / "receipt")
            except ValueError:
                enrollment = roster(Path(os.environ["FHE_ROSTER"]))
                report = {
                    "decision": "quarantine",
                    "digest": file_hash(candidate),
                    "baseline": enrollment["baseline"],
                    "policy": context["policy"],
                    "sites": {
                        s: {"reasons": ["invalid_secure_release"], "metrics": {}}
                        for s in enrollment["sites"]
                    },
                }
                if "poisoning_profile" in context:
                    report["poisoning_profile"] = context["poisoning_profile"]
        else:
            report = assess(context, candidate, parent, contributions)
        if report["decision"] == "quarantine":
            record(context, report)
        response = portal.post(
            QUEUE + job["id"] + "/", json={"lease": job["lease"], "report": report}
        )
        response.raise_for_status()
    return True


def main():
    headers = {
        "Authorization": "Bearer " + os.environ["MODEL_REVIEW_TOKEN"],
        "Host": os.environ.get("REVIEW_PORTAL_HOST", "localhost"),
    }
    with (
        httpx.Client(base_url=os.environ["PORTAL_URL"], headers=headers, timeout=60) as portal,
        httpx.Client(timeout=120) as files,
    ):
        while True:
            flush()
            try:
                if poll(portal, files):
                    continue
            except (OSError, ValueError, httpx.HTTPError, subprocess.CalledProcessError) as error:
                LOG.error("Release review pending (%s)", type(error).__name__)
            time.sleep(3)


if __name__ == "__main__":
    main()
