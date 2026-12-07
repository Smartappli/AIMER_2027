"""One worker per hospital. Portal credentials never accompany a signed object URL."""

import logging
import os
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

LOG = logging.getLogger(__name__)


def fetch_cases(files, inputs, directory):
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
            with files.stream("GET", item["url"]) as response:
                response.raise_for_status()
                with target.open("wb") as stream:
                    for part in response.iter_bytes(1024 * 1024):
                        stream.write(part)
            case[role] = target
        cases.append(case)
    return cases


def compute(job, cases, destination, progress):
    if job["task"] == "count":
        from .counting import count, counter

        model = counter(os.environ.get("COUNT_WEIGHTS"))
        count(
            cases,
            model,
            destination,
            progress,
            tile=int(os.environ.get("COUNT_TILE", "640")),
            overlap_px=int(os.environ.get("COUNT_OVERLAP", "128")),
            confidence=float(os.environ.get("COUNT_CONFIDENCE", ".25")),
            iou=float(os.environ.get("COUNT_IOU", ".5")),
        )
        return
    from .training import Patches, network, save_model, train

    encoder, decoder = job["encoder"], job["decoder"]
    model = network(encoder, decoder)
    if job["task"] == "federated":
        from .federation import Site, dataset_at_site, launch_site

        study = job["study"]
        data = dataset_at_site(os.environ["FEDERATION_DATA_DIR"], study)
        launch_site(Site(model, data, study, job["epochs"], progress))
    elif job["task"] == "segment":
        train(model, Patches(cases), job["epochs"], progress)
    else:
        raise ValueError("Unsupported task")
    save_model(model, destination, encoder, decoder)


def process(portal, files, job):
    path = f"/api/v1/jobs/{job['id']}/"

    def update(action, **values):
        response = portal.post(path, json={"lease": job["lease"], "action": action, **values})
        response.raise_for_status()
        return response.json()

    stop = threading.Event()
    lost = threading.Event()

    def renew():
        while not stop.wait(30):
            try:
                update("heartbeat")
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

        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            cases = fetch_cases(files, job["inputs"], directory)
            destination = directory / (
                "counts.json" if job["task"] == "count" else "model.safetensors"
            )
            compute(job, cases, destination, progress)
            url = update("output")["url"]
            with destination.open("rb") as stream:
                response = files.put(
                    url, content=stream, headers={"Content-Length": str(destination.stat().st_size)}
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
    response = portal.post("/api/v1/jobs/claim/")
    response.raise_for_status()
    job = response.json()["job"]
    if job is not None:
        return process(portal, files, job)
    return None


def main():
    headers = {"Authorization": "Bearer " + os.environ["HOSPITAL_TOKEN"]}
    if host := os.environ.get("HOSPITAL_HOST"):
        headers["Host"] = host
    with (
        httpx.Client(base_url=os.environ["PORTAL_URL"], headers=headers, timeout=60) as portal,
        httpx.Client(timeout=120) as files,
    ):
        while True:
            try:
                if poll(portal, files) is True:
                    continue
            except httpx.HTTPError as error:
                LOG.error("Portal unavailable (%s)", type(error).__name__)
            time.sleep(3)


if __name__ == "__main__":
    main()
