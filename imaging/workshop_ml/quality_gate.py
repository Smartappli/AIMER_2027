"""Run the same independent three-site review for portal models and native Flower rounds."""

import asyncio
import json
import os
import secrets
import shutil
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from safetensors import SafetensorError, safe_open
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from .quality_data import file_hash
from .review_evidence import has_provenance, record_corroboration, release_decision, valid_site
from .validation import alias, evaluate, relative_update


def unpack_review(bundle, folder):
    with zipfile.ZipFile(bundle) as archive:
        files = archive.infolist()
        names = [entry.filename for entry in files]
        if (
            sorted(names) not in (["candidate", "context"], ["candidate", "context", "parent"])
            or any(item.compress_type != zipfile.ZIP_STORED for item in files)
            or archive.getinfo("context").file_size > 65536
        ):
            raise ValueError("Invalid review bundle")
        context = json.loads(archive.read("context"))
        for name in set(names) - {"context"}:
            with archive.open(name) as src, (folder / name).open("wb") as dest:
                shutil.copyfileobj(src, dest)
    return evaluate(
        context,
        folder / "candidate",
        folder / "parent" if "parent" in names else None,
        os.environ["REVIEW_SITE"],
        os.environ["REVIEW_ROOT"],
    )


async def site_review(request):
    token = os.environ.get("REVIEW_ACCESS_TOKEN", "")
    if not token or not secrets.compare_digest(
        request.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()
    ):
        return JSONResponse({}, status_code=403)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        bundle = folder / "input.zip"
        size = 0
        with bundle.open("wb") as output:
            async for chunk in request.stream():
                size += len(chunk)
                if size > int(os.environ.get("REVIEW_MAX_BYTES", 1024**3)):
                    return JSONResponse({}, status_code=413)
                output.write(chunk)
        try:
            verdict = await asyncio.to_thread(unpack_review, bundle, folder)
        except ValueError, KeyError, zipfile.BadZipFile:
            return JSONResponse({}, status_code=400)
        return JSONResponse(verdict)


async def health(request):
    return JSONResponse({"ready": True})


app = Starlette(
    routes=[Route("/evaluate", site_review, methods=["POST"]), Route("/health", health)]
)


def endpoints():
    sites = json.loads(os.environ["REVIEW_ENDPOINTS"])
    if (
        len(sites) != 3
        or len({v["url"] for v in sites.values()}) != 3
        or len({v["token"] for v in sites.values()}) != 3
        or not all(v["token"] for v in sites.values())
    ):
        raise ValueError("Configure three independent review endpoints and credentials")
    return sites


def collect(context, candidate, parent, sites, folder):
    reports = {}
    required_metrics = ("recall", "mae") if context["profile"] == "count" else ("dice",)
    for site, endpoint in sites.items():
        local = {**context, "dataset": context["dataset"] if context["origin"] == site else ""}
        bundle = folder / "request.zip"
        with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.write(candidate, "candidate")
            if parent:
                archive.write(parent, "parent")
            archive.writestr("context", json.dumps(local))
        with bundle.open("rb") as stream:
            response = httpx.post(
                endpoint["url"].rstrip("/") + "/evaluate",
                content=stream,
                headers={"Authorization": "Bearer " + endpoint["token"]},
                timeout=300,
                follow_redirects=False,
                trust_env=False,
            )
        response.raise_for_status()
        report = response.json()
        if not valid_site(report, required_metrics):
            raise ValueError("Incomplete site review")
        if (
            not report["reasons"]
            and context["previous_policies"].get(site, report["policy_digest"])
            != report["policy_digest"]
        ):
            raise ValueError("Site review uses a different policy")
        if (
            site == context["origin"]
            and not context["aggregate"]
            and not report["reasons"]
            and not has_provenance(report)
        ):
            raise ValueError("Missing site provenance")
        reports[alias(site)] = report
    return reports


def model_for(profile):
    if profile == "count":
        from .counting import counter

        return counter(os.environ["COUNT_WEIGHTS"]).model.float()
    from .training import network

    decoder, encoder = profile.split("-", 1)
    return network(encoder, decoder)


def assess(context, candidate, parent=None, contributions=(), *, send=None):
    from .averaging import average_checkpoints

    sites = endpoints()
    if send is None:
        send = collect
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        reports = send(context, candidate, parent, sites, folder)
        if set(reports) != set(sites):
            raise ValueError("Missing site review")
        selected = context.get("poisoning_profile")
        if selected is not None:
            for report in reports.values():
                if not report["reasons"] and report.get("poisoning_profile") != selected:
                    report["reasons"].append("poisoning_profile_unconfirmed")
        record_corroboration(reports)
        result = {
            "digest": file_hash(candidate),
            "sites": reports,
            "policy": context["policy"],
            "baseline": file_hash(parent) if parent else "hospital-reference",
        }
        if selected is not None:
            result["poisoning_profile"] = selected
        origin = context["origin"]
        first = next(iter(reports.values()))
        if context["aggregate"]:
            sizes = [c.get("samples") for c in contributions]
            verified_sizes = all(type(n) is int and n > 0 for n in sizes)
            samples = sum(sizes) if verified_sizes else 0
            if not verified_sizes:
                first["reasons"].append("unverified_samples")
            elif contributions and parent is None:
                first["reasons"].append("missing_baseline")
            elif contributions:
                if len({c["site"] for c in contributions}) != len(contributions) or any(
                    c["site"] not in sites for c in contributions
                ):
                    first["reasons"].append("duplicate_or_unknown_hospital")
                model = model_for(context["profile"])

                def combine(parts, destination):
                    average_checkpoints(
                        model,
                        parent,
                        [p["path"] for p in parts],
                        destination,
                        lambda *_: None,
                        [p["samples"] for p in parts],
                    )

                try:
                    expected = folder / "expected.safetensors"
                    combine(contributions, expected)
                    with (
                        safe_open(candidate, framework="pt") as a,
                        safe_open(expected, framework="pt") as b,
                    ):
                        if (
                            a.metadata() != b.metadata()
                            or relative_update(candidate, expected) != 0
                            or any(not a.get_tensor(k).equal(b.get_tensor(k)) for k in b.keys())
                        ):
                            first["reasons"].append("aggregation_mismatch")
                except ValueError, KeyError, RuntimeError, SafetensorError:
                    first["reasons"].append("aggregation_mismatch")
                if len(contributions) >= 3 and any(r["reasons"] for r in reports.values()):
                    result["leave_one_out"] = {}
                    for index, item in enumerate(contributions):
                        alternate = folder / "alternate.safetensors"
                        try:
                            combine(contributions[:index] + contributions[index + 1 :], alternate)
                            result["leave_one_out"][item["site"]] = send(
                                context, alternate, parent, sites, folder
                            )
                        except (
                            OSError,
                            ValueError,
                            KeyError,
                            RuntimeError,
                            SafetensorError,
                            httpx.HTTPError,
                        ):
                            result.setdefault("diagnostics_unavailable", []).append(item["site"])
            elif origin != "seed" or context["round"] != 0 or parent is not None:
                first["reasons"].append("missing_contributions")
        elif origin in reports:
            samples = reports[origin].get("samples")
            if type(samples) is not int or samples < 1:
                reports[origin]["reasons"].append("unverified_samples")
                samples = 0
        else:
            samples = 0
            first["reasons"].append("unknown_origin")
        result["samples"] = samples
        result["decision"] = release_decision(reports)
        return result
