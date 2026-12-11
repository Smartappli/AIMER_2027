"""Read authorized single-frame DICOM slices from the worker's institutional Orthanc."""

import ipaddress
import json
import os
import re
import ssl
import sys
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{8}){4}")
MAX_INSTANCES = 64
MAX_INSTANCE_BYTES = 64 * 1024**2
MAX_TOTAL_BYTES = 512 * 1024**2


def connection(tenant):
    if not tenant or tenant != os.environ.get("ORTHANC_TENANT"):
        raise ValueError("Orthanc is unavailable for this tenant")
    url = os.environ["ORTHANC_URL"]
    endpoint = urlsplit(url)
    host = endpoint.hostname or ""
    loopback = host == "localhost"
    try:
        loopback |= ipaddress.ip_address(host).is_loopback
    except ValueError:
        pass
    if (
        not host
        or endpoint.username is not None
        or endpoint.query
        or endpoint.fragment
        or not (endpoint.scheme == "https" or (endpoint.scheme == "http" and loopback))
    ):
        raise ValueError("Orthanc needs a fixed HTTPS endpoint")
    source = os.environ["ORTHANC_PASSWORD_FILE"]
    # A one-shot worker can receive the credential through an anonymous stdin pipe.
    secret = (
        sys.stdin.buffer.readline().decode("utf-8")
        if source == "-"
        else Path(source).read_text(encoding="utf-8")
    ).rstrip("\r\n")
    user = os.environ["ORTHANC_USER"]
    if not secret or not user:
        raise ValueError("Missing Orthanc service identity")
    return httpx.Client(
        base_url=url.rstrip("/") + "/",
        auth=(user, secret),
        timeout=30,
        follow_redirects=False,
        trust_env=False,
        verify=ssl.create_default_context(cafile=os.environ.get("ORTHANC_CA_FILE") or None),
        headers={"Accept-Encoding": "identity"},
    )


def read_limited(client, path, accept, limit, target, on_receive=None):
    size = 0
    with client.stream("GET", path, headers={"Accept": accept}) as response:
        response.raise_for_status()
        if response.headers.get("content-encoding", "identity") != "identity":
            raise ValueError("Unexpected content encoding")
        if response.headers.get("content-type", "").split(";")[0].lower() not in {
            accept,
            "application/octet-stream",
        }:
            raise ValueError("Unexpected Orthanc content type")
        for chunk in response.iter_bytes(256 * 1024):
            size += len(chunk)
            if on_receive:
                on_receive(len(chunk))
            if size > limit:
                raise ValueError("Orthanc transfer exceeds study limits")
            target.write(chunk)
    if not size:
        raise ValueError("Empty Orthanc response")
    return size


def retrieve(tenant, descriptor, directory, *, on_receive=None):
    import io

    reference = descriptor["id"]
    resource = descriptor["resource"]
    if (
        resource not in ("instance", "series")
        or not isinstance(reference, str)
        or not ID.fullmatch(reference)
    ):
        raise ValueError("Invalid Orthanc reference")
    with connection(tenant) as client:
        instances = [reference]
        if resource == "series":
            metadata = io.BytesIO()
            read_limited(
                client, "series/" + reference, "application/json", 128 * 1024, metadata, on_receive
            )
            series = json.loads(metadata.getvalue())
            if series.get("ID") != reference:
                raise ValueError("Orthanc series mismatch")
            instances = series["Instances"]
        if (
            not isinstance(instances, list)
            or not 1 <= len(instances) <= MAX_INSTANCES
            or not all(isinstance(s, str) and ID.fullmatch(s) for s in instances)
            or len(set(instances)) != len(instances)
        ):
            raise ValueError("Invalid or oversized Orthanc series")
        cases = []
        remaining = MAX_TOTAL_BYTES
        for index, uid in enumerate(instances):
            path = directory / f"slice-{index}.dcm"
            with path.open("xb") as target:
                remaining -= read_limited(
                    client,
                    "instances/" + uid + "/file",
                    "application/dicom",
                    min(remaining, MAX_INSTANCE_BYTES),
                    target,
                    on_receive,
                )
            cases.append({"image": path, "orthanc_instance_id": uid})
        return cases
