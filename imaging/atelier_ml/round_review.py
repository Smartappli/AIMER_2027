"""Bind Flower updates to enrolled sites and review them before the next broadcast."""

import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path

import numpy as np
import torch
from flwr.common import ndarrays_to_parameters, parameters_to_ndarrays
from safetensors.torch import load_file

from .averaging import average_checkpoints
from .quality_audit import flush, record
from .quality_data import file_hash, metadata
from .quality_gate import assess, endpoints
from .training import save_model


def signature(key, challenge, site, inventory, arrays):
    mac = hmac.new(key.encode(), digestmod=hashlib.sha256)
    mac.update(json.dumps([challenge, site, inventory], sort_keys=True).encode())
    for array in arrays:
        mac.update(json.dumps([str(array.dtype), array.shape]).encode())
        mac.update(np.ascontiguousarray(array).tobytes())
    return mac.hexdigest()


class RoundReview:
    def __init__(self, model, study, folder):
        self.model = model
        self.study = study
        self.folder = Path(folder)
        self.parent = Path(os.environ["FLOWER_BASELINE"])
        self.tokens = json.loads(os.environ["FLOWER_SITE_TOKENS"])
        if (
            set(self.tokens) != set(endpoints())
            or len(set(self.tokens.values())) != 3
            or not all(self.tokens.values())
        ):
            raise ValueError("Configure three distinct enrolled Flower identities")
        self.model.load_state_dict(load_file(str(self.parent)), strict=True)
        self.run = secrets.token_hex(16)
        self.policies = {}
        self.review(self.context(0, "seed", True), self.parent)

    def context(self, number, origin, aggregate):
        return {
            "study": self.study,
            "attempt": 1,
            "id": f"{self.run}.{origin}",
            "round": number,
            "policy": os.environ.get("MODEL_REVIEW_POLICY", "v1"),
            "profile": "unet-resnet18",
            "origin": origin,
            "dataset": "federation",
            "aggregate": aggregate,
            "previous_policies": self.policies,
        }

    def review(self, context, candidate, contributions=()):
        report = assess(
            context, candidate, self.parent if context["round"] else None, contributions
        )
        if report["decision"] != "approved":
            record(context, report)
            flush()
            raise ValueError("Federated checkpoint quarantined")
        self.policies = {
            site: evidence["policy_digest"] for site, evidence in report["sites"].items()
        }
        return report["samples"]

    def authenticated_update(self, number, result, seen):
        message = result.metrics
        arrays = parameters_to_ndarrays(result.parameters)
        site = message["site"]
        inventory = json.loads(message["inventory"])
        if (
            site not in self.tokens
            or site in seen
            or inventory["samples"] != result.num_examples
            or not hmac.compare_digest(
                signature(self.tokens[site], f"{self.run}.{number}", site, inventory, arrays),
                message["signature"],
            )
        ):
            raise ValueError("Unverified hospital update")
        self.model.load_state_dict(load_file(str(self.parent)))
        with torch.no_grad():
            for param, update in zip(self.model.parameters(), arrays, strict=True):
                value = torch.from_numpy(update)
                if value.shape != param.shape or value.dtype != param.dtype:
                    raise ValueError("Incompatible hospital update")
                param.copy_(value)
        path = self.folder / (site + ".safetensors")
        save_model(self.model, path, "resnet18", "unet", result.num_examples, metadata(inventory))
        return site, path

    def combine(self, number, results):
        contributions = []
        seen = set()
        for _, result in results:
            try:
                site, path = self.authenticated_update(number, result, seen)
            except TypeError, ValueError, KeyError, RuntimeError, EOFError:
                context = self.context(number, "round", True)
                digest = hashlib.sha256()
                for wire in result.parameters.tensors:
                    digest.update(len(wire).to_bytes(8))
                    digest.update(wire)
                report = {
                    "decision": "quarantine",
                    "digest": digest.hexdigest(),
                    "policy": context["policy"],
                    "baseline": file_hash(self.parent),
                    "sites": {
                        s: {"reasons": ["unverified_update"], "metrics": {}} for s in self.tokens
                    },
                }
                record(context, report)
                flush()
                raise ValueError("Invalid federated contribution") from None
            seen.add(site)
            samples = self.review(self.context(number, site, False), path)
            contributions.append({"site": site, "samples": samples, "path": path})
        if seen != set(self.tokens):
            raise ValueError("Missing hospital update")
        contributions.sort(key=lambda c: c["site"])
        candidate = self.folder / f"round-{number}.safetensors"
        average_checkpoints(
            self.model,
            self.parent,
            [c["path"] for c in contributions],
            candidate,
            lambda *_: None,
            [c["samples"] for c in contributions],
        )
        self.review(self.context(number, "round", True), candidate, contributions)
        self.model.load_state_dict(load_file(str(candidate)))
        self.parent = candidate
        return ndarrays_to_parameters(
            [p.detach().numpy().copy() for p in self.model.parameters()]
        ), {}
