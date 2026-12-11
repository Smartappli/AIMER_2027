"""Resolve public publication identifiers to reusable PDF copies through primary services."""

import json
import os
import re
import time
from urllib.parse import quote, urljoin, urlsplit

import httpx
import xmltodict

from langchain_scientific_literature.base import normalize_doi

from .guardrails import append_bounded

PMC = "https://pmc-oa-opendata.s3.amazonaws.com"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
MAX_PDF = 24 * 1024**2
DOI = re.compile(r"10\.\d{4,9}/[^\s<>\x00-\x1f]{1,200}", re.I)
ARXIV = re.compile(r"(?:[a-z]+(?:[.-][a-z]+)*/\d{7}|\d{4}\.\d{4,5})")
PMID = re.compile(r"pmid:[1-9]\d{0,8}")
VERSION = re.compile(r"v[1-9]\d{0,8}")
PMC_ID = re.compile(r"PMC[1-9]\d*")
HOSTS = {
    "arxiv.org",
    "export.arxiv.org",
    "zenodo.org",
    "journals.plos.org",
    "link.springer.com",
    "www.nature.com",
    "www.frontiersin.org",
    "www.mdpi.com",
    "mdpi-res.com",
    "pmc-oa-opendata.s3.amazonaws.com",
}


def allowed_license(value):
    value = str(value).strip().lower().replace("_", "-").replace(" ", "-")
    if value in {"cc-by", "cc-by-sa", "cc0"}:
        return value
    match = re.fullmatch(
        r"https?://creativecommons\.org/(licenses/(by|by-sa)/[1-4]\.0|publicdomain/zero/1\.0)/?",
        value,
    )
    if match:
        return "cc-" + match[2] if match[2] else "cc0"
    return ""


def body(client, url, *, limit=2 * 1024**2, params=None):
    deadline = time.monotonic() + 30
    with client.stream("GET", url, params=params) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_bytes(65536):
            if time.monotonic() > deadline:
                raise TimeoutError("Metadata download timed out")
            append_bounded(data, chunk, limit)
        return bytes(data)


def download(client, url):
    deadline = time.monotonic() + 45
    hosts = HOSTS | set(os.getenv("LITERATURE_PDF_HOSTS", "").lower().split(","))
    for _ in range(5):
        parsed = urlsplit(url)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in hosts
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (443, None)
        ):
            return None
        with client.stream("GET", url, follow_redirects=False) as response:
            if response.is_redirect:
                url = urljoin(url, response.headers["location"])
                continue
            if response.status_code in {401, 403, 404, 410, 451}:
                return None
            response.raise_for_status()
            payload = bytearray()
            for block in response.iter_bytes(65536):
                if time.monotonic() > deadline:
                    raise TimeoutError("PDF download timed out")
                append_bounded(payload, block, MAX_PDF)
            if payload.startswith(b"%PDF-"):
                return bytes(payload), url
            return None
    return None


def doi_locations(client, doi):
    email = os.getenv("UNPAYWALL_EMAIL")
    if not email or not DOI.fullmatch(doi):
        return
    endpoint = "https://api.unpaywall.org/v2/" + quote(doi, safe="/")
    try:
        work = json.loads(body(client, endpoint, params={"email": email}))
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return
        raise
    if str(work.get("doi", "")).casefold() != doi.casefold():
        return
    for loc in work.get("oa_locations") or []:
        url = loc.get("url_for_pdf")
        if url and (license_code := allowed_license(loc.get("license"))):
            yield url, license_code, endpoint


def pmc_locations(client, pmcid, uid):
    if not PMC_ID.fullmatch(pmcid):
        return
    listing = xmltodict.parse(
        body(
            client, PMC, params={"list-type": "2", "prefix": f"metadata/{pmcid}.", "max-keys": "30"}
        ),
        force_list=("Contents",),
    )
    for entry in reversed(listing["ListBucketResult"].get("Contents", [])):
        key = entry["Key"]
        if not re.fullmatch(rf"metadata/{pmcid}\.[1-9]\d*\.json", key):
            continue
        source = f"{PMC}/{key}"
        record = json.loads(body(client, source))
        license_code = allowed_license(record.get("license_code"))
        if (
            not license_code
            or str(record.get("pmid")) != uid
            or record.get("pmcid") != pmcid
            or str(record.get("is_retracted")).lower() in {"yes", "true", "1"}
        ):
            continue
        obj = urlsplit(record.get("pdf_url") or "")
        prefix = key.removeprefix("metadata/").removesuffix(".json")
        if (
            obj.netloc in {"pmc-oa-opendata", "pmc-oa-opendata.s3.amazonaws.com"}
            and obj.path == f"/{prefix}/{prefix}.pdf"
        ):
            yield PMC + obj.path, license_code, source


def arxiv_record(client, pid):
    data = xmltodict.parse(
        body(
            client,
            "https://oaipmh.arxiv.org/oai",
            params={
                "verb": "GetRecord",
                "metadataPrefix": "arXivRaw",
                "identifier": "oai:arXiv.org:" + pid,
            },
        ),
        force_list=("version",),
    )
    record = (
        data["OAI-PMH"]
        .get("GetRecord", {})
        .get("record", {})
        .get("metadata", {})
        .get("arXivRaw", {})
    )
    return record if record.get("id") == pid else {}


def arxiv_version(record):
    versions = [
        item["@version"]
        for item in record.get("version", [])
        if isinstance(item, dict) and VERSION.fullmatch(item.get("@version", ""))
    ]
    return max(versions, key=lambda version: int(version[1:]), default="")


def locations(client, pid, revision, doi):
    doi = normalize_doi(doi)
    if PMID.fullmatch(pid):
        uid = pid[5:]
        record = json.loads(
            body(
                client,
                EUTILS + "/esummary.fcgi",
                params={"db": "pubmed", "id": uid, "retmode": "json"},
            )
        )["result"].get(uid, {})
        if not record or record.get("error"):
            return
        ids = {i["idtype"]: str(i["value"]) for i in record.get("articleids", [])}
        doi = normalize_doi(ids.get("doi")) or doi
        try:
            for url, license_code, source in pmc_locations(client, ids.get("pmc", ""), uid):
                yield url, license_code, source, doi
        except httpx.HTTPStatusError as error:
            if error.response.status_code not in {401, 403, 404, 410}:
                raise
    elif ARXIV.fullmatch(pid) and VERSION.fullmatch(revision):
        record = arxiv_record(client, pid)
        if arxiv_version(record) != revision:
            return
        doi = normalize_doi(record.get("doi")) or doi
        if license_code := allowed_license(record.get("license")):
            yield (
                f"https://arxiv.org/pdf/{pid}{revision}",
                license_code,
                f"https://arxiv.org/abs/{pid}{revision}",
                doi,
            )
        return
    elif not (pid.startswith("https://doi.org/") and doi and normalize_doi(pid) == doi):
        raise ValueError("Invalid public article identifier or version")
    for url, license_code, source in doi_locations(client, doi):
        yield url, license_code, source, doi


def acquire(client, pid, revision, doi):
    last_error = None
    for url, license_code, source, resolved_doi in locations(client, pid, revision, doi):
        try:
            result = download(client, url)
        except (httpx.HTTPError, TimeoutError, ValueError) as error:
            last_error = error
            continue
        if result:
            pdf, final = result
            return pdf, final, license_code, source, resolved_doi
    if last_error:
        raise last_error
    return None
