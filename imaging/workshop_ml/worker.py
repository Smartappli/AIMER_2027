"""One worker per hospital. Portal credentials never accompany a signed object URL."""

import argparse
import hashlib
import json
import logging
import os
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from .resources import ProcessResources
from .review_evidence import valid_sha256
from .tracking import worker_experiment

LOG = logging.getLogger(__name__)


def object_request(url):
    location, marker, capability = url.partition("#aimer=")
    return location, ({"Authorization": "AIMER-Object " + capability} if marker else {})


def download(files, url, target, on_receive=None, *, hasher=None):
    location, headers = object_request(url)
    with files.stream("GET", location, headers=headers) as response:
        response.raise_for_status()
        with target.open("wb") as stream:
            for part in response.iter_bytes(1024 * 1024):
                if on_receive:
                    on_receive(len(part))
                if hasher is not None:
                    hasher.update(part)
                stream.write(part)


class CheckpointDigestUnavailable(ValueError):
    """The assignment has no valid SHA-256 from a prior release decision."""


class CheckpointContentMismatch(ValueError):
    """The checkpoint was empty or its bytes differed from the approved artifact."""


def download_reviewed(files, item, target, on_receive=None):
    if not isinstance(item, dict) or not valid_sha256(item.get("sha256")):
        raise CheckpointDigestUnavailable("Missing or invalid approved checkpoint digest")
    if not isinstance(item.get("url"), str) or not item["url"]:
        raise ValueError("Missing checkpoint URL")
    with TemporaryDirectory(dir=target.parent) as tmp:
        pending = Path(tmp) / "checkpoint"
        digest = hashlib.sha256()
        download(files, item["url"], pending, on_receive, hasher=digest)
        if pending.stat().st_size == 0 or digest.hexdigest() != item["sha256"]:
            raise CheckpointContentMismatch("Checkpoint differs from the approved artifact")
        pending.replace(target)


def fetch_cases(files, inputs, directory, on_receive=None):
    cases = []
    for idx, record in enumerate(inputs):
        case = {}
        for role, item in record.items():
            suffix = item["suffix"]
            if role not in {"image", "mask"} or suffix not in {
                ".png",
                ".tif",
                ".tiff",
                ".svs",
                ".dcm",
                ".nii",
                ".nii.gz",
            }:
                raise ValueError("Invalid object manifest")
            target = directory / f"{idx}-{role}{suffix}"
            download(files, item["url"], target, on_receive)
            case[role] = target
        cases.append(case)
    return cases


def compute(job, cases, destination, progress, tracking=None, parent=None):
    device = job.get("device", "cpu")
    if job["task"] == "count":
        from .counting import count, counter

        model = counter(os.environ.get("COUNT_WEIGHTS"))
        report = count(
            cases,
            model,
            destination,
            progress,
            tile=int(os.environ.get("COUNT_TILE", "640")),
            overlap_px=int(os.environ.get("COUNT_OVERLAP", "128")),
            confidence=float(os.environ.get("COUNT_CONFIDENCE", ".25")),
            iou=float(os.environ.get("COUNT_IOU", ".5")),
            device="cpu",
        )
        if tracking:
            tracking.metric("images_processed", len(report["cases"]))
            tracking.metric(
                "planes_processed", sum(len(case["planes"]) for case in report["cases"])
            )
        return
    from .site_training import dataset_directory, restore, train_counter

    directory = dataset_directory(job["dataset"]) if job.get("dataset") else None
    if job["task"] == "train_counter" and directory is not None:
        train_counter(
            directory, parent, destination, job["epochs"], progress, tracking, device=device
        )
        return
    from .training import Patches, network, save_model, train

    encoder, decoder = job["encoder"], job["decoder"]
    model = network(encoder, decoder)
    if job["task"] == "federated":
        from .federation import Site, dataset_at_site, launch_site

        study = job["study"]
        data = dataset_at_site(os.environ["FEDERATION_DATA_DIR"], study)
        participant = Site(
            model, data, study, job["epochs"], progress, tracking=tracking, device=device
        )
        launch_site(participant)
        if participant.secure:
            participant.secure.save_result(destination)
            return
    elif job["task"] == "segment":
        if parent is not None:
            restore(
                model,
                parent,
                {"task": "binary-segmentation", "encoder": encoder, "decoder": decoder},
            )
        if directory is not None:
            from .federation import dataset_at_site

            data = dataset_at_site(directory)
        else:
            data = Patches(cases)
        train(model, data, job["epochs"], progress, device=device, tracking=tracking)
    else:
        raise ValueError("Unsupported task")
    from .quality_data import metadata, segmentation_inventory

    save_model(
        model, destination, encoder, decoder, len(data), metadata(segmentation_inventory(data))
    )


def process(portal, files, job):
    with ProcessResources(track_transfers=True, device=job.get("device", "cpu")) as resources:
        return process_attempt(portal, files, job, resources)


def process_attempt(portal, files, job, resources):
    path = f"/api/v1/jobs/{job['id']}/"

    def update(action, **values):
        if action in {"heartbeat", "progress", "done", "failed"} and "resources" not in values:
            values["resources"] = resources.snapshot()
        response = portal.post(path, json={"lease": job["lease"], "action": action, **values})
        response.raise_for_status()
        return response.json()

    stop = threading.Event()
    lost = threading.Event()
    tracking = None

    def renew():
        while not stop.wait(30):
            try:
                from .hardware import inventory

                sample = resources.snapshot()
                update("heartbeat", inventory=inventory(), resources=sample)
                if tracking is not None:
                    tracking.resource_sample(sample)
            except httpx.HTTPError:
                lost.set()
                return

    thread = threading.Thread(target=renew, daemon=True)
    thread.start()
    try:
        last_time = 0.0

        def progress(done, total):
            nonlocal last_time
            if lost.is_set():
                raise RuntimeError("Lease lost")
            now = time.monotonic()
            if done in (0, total) or now - last_time >= 1:
                update("progress", completed=done, total=total)
                last_time = now

        with worker_experiment(job, resources) as tracking, TemporaryDirectory() as tmp:
            directory = Path(tmp)
            if job["task"] == "count" and job.get("dataset") == "orthanc":
                from .orthanc import retrieve

                descriptor = directory / "reference.json"
                download(files, job["inputs"][0]["image"]["url"], descriptor, resources.receive)
                cases = retrieve(
                    job["tenant_schema"],
                    json.loads(descriptor.read_bytes()),
                    directory,
                    on_receive=resources.receive,
                )
            else:
                cases = fetch_cases(files, job["inputs"], directory, resources.receive)
            destination = directory / (
                "counts.json" if job["task"] == "count" else "model.safetensors"
            )
            parent = None
            if job.get("parent_model") is not None:
                parent = directory / "parent.safetensors"
                download_reviewed(files, job["parent_model"], parent, resources.receive)
            if job.get("contributions"):
                from .averaging import average_checkpoints
                from .counting import counter
                from .training import network

                paths = []
                samples = []
                for index, contribution in enumerate(job["contributions"]):
                    target = directory / f"contribution-{index}.safetensors"
                    download_reviewed(files, contribution, target, resources.receive)
                    paths.append(target)
                    samples.append(contribution["samples"])
                model = (
                    counter(os.environ.get("COUNT_WEIGHTS")).model
                    if job["task"] == "train_counter"
                    else network(job["encoder"], job["decoder"])
                )
                average_checkpoints(model, parent, paths, destination, progress, samples)
            else:
                compute(job, cases, destination, progress, tracking=tracking, parent=parent)
            url, headers = object_request(update("output")["url"])
            with destination.open("rb") as stream:
                response = files.put(
                    url,
                    content=resources.sending(stream),
                    headers={**headers, "Content-Length": str(destination.stat().st_size)},
                )
                response.raise_for_status()
            update("done")
    except Exception as error:
        # Logs shared with operators include no body, signed URL or medical identifiers.
        LOG.error("Job %s failed (%s)", job["id"], type(error).__name__)
        update("failed")
        return False
    finally:
        stop.set()
        thread.join()
    return True


def poll(portal, files):
    from .hardware import inventory

    report = inventory()
    response = portal.post("/api/v1/jobs/claim/", json=report)
    response.raise_for_status()
    job = response.json()["job"]
    if job is not None:
        return process(portal, files, job)
    return None


def portal_headers():
    token_file = os.environ.get("HOSPITAL_TOKEN_FILE")
    token = Path(token_file).read_text().strip() if token_file else os.environ["HOSPITAL_TOKEN"]
    headers = {"Authorization": "Bearer " + token}
    if host := os.environ.get("HOSPITAL_HOST"):
        headers["Host"] = host
    return headers


def check_connection(require_online, timeout=90):
    """Verify the TLS route and site identity without claiming or acknowledging a job."""
    node = os.environ["WORKER_NODE_ID"]
    deadline = time.monotonic() + timeout
    message = "Worker has not reported its inventory yet"
    with httpx.Client(
        base_url=os.environ["PORTAL_URL"], headers=portal_headers(), timeout=5
    ) as api:
        while True:
            try:
                response = api.get("/api/v1/worker/status/", params={"node": node})
                if response.status_code < 500:
                    if response.status_code != 200:
                        raise SystemExit(
                            f"Portal rejected the worker status request (HTTP {response.status_code})"
                        )
                    status = response.json()
                    if (
                        status.get("schema") != os.environ["HOSPITAL_SCHEMA"]
                        or status.get("node") != node
                    ):
                        raise SystemExit("The portal returned a different hospital or node")
                    if not require_online or status.get("online") is True:
                        print(
                            f"Authenticated site {status['schema']}, node {node}, online={status['online']}"
                        )
                        return
                else:
                    message = f"Portal unavailable (HTTP {response.status_code})"
            except httpx.TransportError as error:
                message = f"Portal connection failed ({type(error).__name__}). Check DNS, TLS and the CA bundle"
            if time.monotonic() >= deadline:
                raise SystemExit(message)
            time.sleep(2)


def serve(slots):
    import torch

    torch.set_num_threads(
        max(1, min(torch.get_num_threads(), (os.process_cpu_count() or 1) // slots))
    )
    with (
        httpx.Client(
            base_url=os.environ["PORTAL_URL"], headers=portal_headers(), timeout=60
        ) as portal,
        httpx.Client(timeout=120) as files,
    ):
        while True:
            try:
                if poll(portal, files) is True:
                    continue
            except httpx.HTTPError as error:
                LOG.error("Portal unavailable (%s)", type(error).__name__)
            time.sleep(3)


def main():
    from .hardware import inventory, slot_count

    slots = slot_count(inventory())
    if slots == 1:
        return serve(1)
    # Separate allocators and memory samples for simultaneously running hospital jobs.
    pool = ProcessPoolExecutor(max_workers=slots, mp_context=get_context("spawn"))
    try:
        workers = [pool.submit(serve, slots) for _ in range(slots)]
        finished, _ = wait(workers, return_when=FIRST_COMPLETED)
        for child in finished:
            child.result()
    finally:
        pool.terminate_workers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hospital imaging worker")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true", help="Verify portal and tenant credentials")
    mode.add_argument("--check", action="store_true", help="Also verify a recent inventory report")
    args = parser.parse_args()
    if args.probe or args.check:
        check_connection(args.check)
    else:
        main()
