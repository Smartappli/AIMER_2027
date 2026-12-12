"""Three independent hospital authorities authorize and open one encrypted Flower sum."""

import argparse
import json
import os
import struct
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from safetensors import safe_open
from safetensors.torch import load_file, save_file

from .averaging import DATA_FIELDS
from .quality_audit import flush, record
from .quality_data import file_hash, metadata
from .review_evidence import (
    corroborated_metrics,
    has_provenance,
    release_decision,
    valid_site,
    valid_warnings,
)
from .secure_protocol import Exchange, crypto, digest, enroll, protocol_profile, publish, roster
from .training import network, save_model_state
from .validation import evaluate

SCALE = 1 << 20
PROFILE = "unet-resnet18"


def distinct_roots(*paths):
    roots = [Path(p).resolve() for p in paths]
    for i, root in enumerate(roots):
        if any(root.is_relative_to(other) or other.is_relative_to(root) for other in roots[:i]):
            raise ValueError("Public, reviewer and hospital-private directories must be disjoint")
    return roots


def fixed(tensor):
    values = tensor.double().numpy()
    if not np.isfinite(values).all() or np.any(np.abs(values) > 32):
        raise ValueError("Parameter out of fixed-point range")
    return np.rint(values * SCALE).astype("<i8")


def layout(model):
    return {k: v for k, v in model.named_parameters() if v.is_floating_point() and ".dfl." not in k}


def model_plan():
    """Describe the enrolled architecture without loading or allocating model weights."""
    with torch.device("meta"):
        parameters = layout(network())
    coordinates = sum(parameter.numel() for parameter in parameters.values())
    return {
        "model_profile": PROFILE,
        "tensor_count": len(parameters),
        "profile": protocol_profile(coordinates),
    }


def identity(source):
    return {k: v for k, v in (source.metadata() or {}).items() if k not in DATA_FIELDS}


def encode_candidate(candidate, parent, names, samples, destination):
    with safe_open(parent, framework="pt") as base, safe_open(candidate, framework="pt") as src:
        if (
            identity(base) != identity(src)
            or base.keys() != src.keys()
            or int(src.metadata()["training_examples"]) != samples
        ):
            raise ValueError("Incompatible checkpoint or sample count")
        with destination.open("xb") as out:
            out.write(struct.pack("<Q", sum(p.numel() for p in names.values())))
            for name in src.keys():
                tensor, ref = src.get_tensor(name), base.get_tensor(name)
                if tensor.shape != ref.shape or tensor.dtype != ref.dtype:
                    raise ValueError("Unexpected checkpoint layout")
                if name not in names and not torch.equal(tensor, ref):
                    raise ValueError("Local model buffers must remain private")
            for name in names:
                out.write(fixed(src.get_tensor(name)).tobytes())


def check_sum(parent, paths, names, weights, opened, destination, samples):
    """Verify every decrypted numerator against independently approved private checkpoints."""
    state = load_file(str(parent))
    with ExitStack() as stack, opened.open("rb") as stream:
        if stream.read(8) != struct.pack("<Q", sum(p.numel() for p in names.values())):
            raise ValueError("Unexpected aggregate length")
        sources = [stack.enter_context(safe_open(p, framework="pt")) for p in paths]
        for name, param in names.items():
            total = np.zeros(param.shape, dtype="<i8")
            for source, weight in zip(sources, weights, strict=True):
                total += fixed(source.get_tensor(name)) * weight
            if stream.read(total.nbytes) != total.tobytes():
                raise ValueError("Encrypted sum differs from the approved candidates")
            state[name] = torch.from_numpy(total.astype(np.float64) / (SCALE * sum(weights))).to(
                param.dtype
            )
        if stream.read(1):
            raise ValueError("Trailing aggregate parameters")
    with safe_open(parent, framework="pt") as base:
        save_file(
            state,
            str(destination),
            metadata={**identity(base), "training_examples": str(sum(samples))},
        )


def same_model(left, right):
    with safe_open(left, framework="pt") as a, safe_open(right, framework="pt") as b:
        return (
            a.metadata() == b.metadata()
            and a.keys() == b.keys()
            and all(
                a.get_tensor(k).dtype == b.get_tensor(k).dtype
                and torch.equal(a.get_tensor(k), b.get_tensor(k))
                for k in a.keys()
            )
        )


def approved_model(x, transcript):
    approvals = [x.signed(site, "release") for site in x.sites]
    if any(v != approvals[0] for v in approvals) or approvals[0]["transcript"] != transcript:
        raise ValueError("Three matching final release signatures are required")
    return x.get(approvals[0]["model"])


def exchange(enrollment, number, parent, public, folder):
    return Exchange(
        enrollment,
        number,
        file_hash(parent),
        public,
        folder,
        timeout=int(os.getenv("FHE_TIMEOUT_SECONDS", "3600")),
    )


def aggregate_evidence(x, assessments, model_digest, transcript):
    reports = {}
    for site, assessment in zip(x.sites, assessments, strict=True):
        evidence = assessment["evidence"]
        if (
            assessment["model"] != model_digest
            or assessment["transcript"] != transcript
            or not valid_site(evidence, ("dice",))
            or evidence.get("policy_digest") != x.enrollment["sites"][site]["policy_digest"]
            or evidence.get("poisoning_profile") != x.enrollment.get("poisoning_profile")
            or evidence["reasons"]
        ):
            raise ValueError("Incomplete independent release evidence")
        reports[site] = evidence
    return reports


class HospitalPeer:
    def __init__(self, x, site, state, inbox, review, policy_root, parent, model):
        self.x, self.site, self.key = x, site, state / "signing.key"
        self.state, self.inbox, self.review = state, inbox / x.session, review / x.session
        self.policy_root, self.parent, self.names = policy_root, parent, layout(model)
        self.rules = {s: v["policy_digest"] for s, v in x.enrollment["sites"].items()}
        self.context = {
            "study": x.enrollment["study"],
            "id": x.session + "." + site,
            "round": x.number,
            "attempt": 1,
            "profile": PROFILE,
            "policy": x.enrollment["policy"],
            "previous_policies": self.rules,
            "dataset": "federation",
        }
        if "poisoning_profile" in x.enrollment:
            self.context["poisoning_profile"] = x.enrollment["poisoning_profile"]

    def announce(self, stage, payload, *, private=False):
        self.x.announce(self.site, self.key, stage, payload, self.review if private else None)

    def check(self, origin, candidate, *, seed=False, aggregate=False):
        context = {**self.context, "origin": origin, "aggregate": aggregate}
        evidence = evaluate(
            context, candidate, None if seed else self.parent, self.site, self.policy_root
        )
        valid = (
            valid_site(evidence, ("dice",))
            and evidence.get("policy_digest") == self.rules[self.site]
        )
        if (
            valid
            and not evidence["reasons"]
            and (evidence.get("poisoning_profile") != context.get("poisoning_profile"))
        ):
            evidence["reasons"].append("poisoning_profile_unconfirmed")
        if (
            not valid
            or evidence["reasons"]
            or (origin == self.site and not aggregate and not has_provenance(evidence))
        ):
            self.quarantine(
                file_hash(candidate),
                evidence if valid else {"metrics": {}, "reasons": ["unverifiable"]},
            )
            raise ValueError("Independent hospital quality review failed")
        return evidence

    def quarantine(self, checksum, evidence):
        report = {
            "digest": checksum,
            "baseline": self.x.baseline,
            "policy": self.context["policy"],
            "decision": "quarantine",
            "sites": {self.site: evidence},
        }
        if "poisoning_profile" in self.context:
            report["poisoning_profile"] = self.context["poisoning_profile"]
        self.announce("quarantine", {"decision": "quarantine"})
        record(self.context, report)
        flush()

    def check_corroboration(self, checksum, reports, local):
        metrics = corroborated_metrics(reports)
        if metrics:
            reasons = [f"corroborated.{metric}" for metric in sorted(metrics)]
            self.quarantine(checksum, {**local, "reasons": reasons})
            raise ValueError("Independent holdouts corroborate a model regression")

    def review_candidates(self, candidates, local):
        # Position zero describes the seed, followed by one candidate per enrolled site.
        binding = digest(candidates)
        self.announce(
            "review",
            {"candidates": binding, "warnings": [r.get("holdout_warnings", []) for r in local]},
            private=True,
        )
        votes = {s: self.x.signed(s, "review", self.review) for s in self.x.sites}
        for vote in votes.values():
            warnings = vote.get("warnings")
            if (
                vote.get("candidates") != binding
                or not isinstance(warnings, list)
                or len(warnings) != len(local)
                or not all(valid_warnings(w, ("dice",)) for w in warnings)
            ):
                raise ValueError("Incomplete or inconsistent independent candidate reviews")
        checksums = [self.x.baseline, *(c["candidate"] for c in candidates)]
        for index, checksum in enumerate(checksums):
            reports = {
                s: {"holdout_warnings": vote["warnings"][index]} for s, vote in votes.items()
            }
            self.check_corroboration(checksum, reports, local[index])
        return digest(votes)

    def run(self):
        x = self.x
        # Exclusive, persistent per-roster/round claim, even when a previous run crashed.
        # Re-enroll with fresh keys and nonce after an aborted attempt.
        claim = self.state / (digest(x.enrollment) + "." + str(x.number) + ".started")
        with claim.open("xb") as claimed:
            claimed.write(x.session.encode())
            claimed.flush()
            os.fsync(claimed.fileno())
        try:
            return self.review_round()
        except Exception:
            if not (x.public / f"{self.site}.quarantine.json").exists():
                self.quarantine(x.baseline, {"reasons": ["secure_round_failed"], "metrics": {}})
            raise

    def review_round(self):
        x, site = self.x, self.site
        seed_evidence = self.check("seed", self.parent, seed=x.number == 1, aggregate=True)
        secret, share = x.local / "round.key", x.local / "key.share"
        crypto("keyshare", x.seed, secret, share)
        self.announce("setup", {"share": x.put(share)})
        pk = x.collective()
        candidate = x.wait(self.inbox / "candidate.safetensors")
        # Verify a private immutable copy before passing it on to authorized reviewers.
        checksum = x.put(candidate, self.review)
        approved = self.check(site, x.get(checksum, self.review))
        samples = approved["samples"]
        if type(samples) is not int or not 1 <= samples <= 1_000_000:
            raise ValueError("Invalid reviewed sample count")
        self.announce("candidate", {"candidate": checksum, "samples": samples}, private=True)
        candidates = [x.signed(s, "candidate", self.review) for s in x.sites]
        paths = [x.get(c["candidate"], self.review) for c in candidates]
        local = [
            approved if s == site else self.check(s, path)
            for s, path in zip(x.sites, paths, strict=True)
        ]
        reviews = self.review_candidates(candidates, [seed_evidence, *local])
        values, cipher = x.local / "fixed", x.local / "encrypted"
        encode_candidate(paths[x.sites.index(site)], self.parent, self.names, samples, values)
        crypto("encrypt", pk, values, cipher)
        self.announce(
            "update",
            {
                "candidate": checksum,
                "samples": samples,
                "cipher": x.put(cipher),
                "reviews": reviews,
                "key": file_hash(pk),
            },
        )
        updates, weights, encrypted, transcript = x.transcript()
        for c, update in zip(candidates, updates, strict=True):
            if (update["candidate"], update["samples"], update["reviews"], update["key"]) != (
                c["candidate"],
                c["samples"],
                reviews,
                file_hash(pk),
            ):
                raise ValueError("Ciphertext identity differs from approved candidate")
        consent = {"transcript": transcript}
        self.announce("consent", consent)
        if any(x.signed(s, "consent") != consent for s in x.sites):
            raise ValueError("Three matching consents are required to open the sum")
        part = x.local / "partial"
        crypto("partial", secret, encrypted, part)
        secret.unlink()
        self.announce(
            "partial", {"transcript": transcript, "share": x.put(part, self.review)}, private=True
        )
        partials = [x.signed(s, "partial", self.review) for s in x.sites]
        if len({v["share"] for v in partials}) != 3 or any(
            v["transcript"] != transcript for v in partials
        ):
            raise ValueError("Three distinct bound shares are required")
        opened, model = x.local / "opened", x.local / "aggregate.safetensors"
        crypto("open", encrypted, *[x.get(v["share"], self.review) for v in partials], opened)
        check_sum(
            self.parent, paths, self.names, weights, opened, model, [v["samples"] for v in updates]
        )
        first = x.sites[0]
        if site == first:
            self.announce("proposal", {"model": x.put(model, self.review)}, private=True)
        proposed = x.get(x.signed(first, "proposal", self.review)["model"], self.review)
        if not same_model(model, proposed):
            raise ValueError("Aggregate checkpoint differs from the verified sum")
        evidence = self.check("aggregate", proposed, aggregate=True)
        model_digest = file_hash(proposed)
        self.announce(
            "assessment",
            {"model": model_digest, "transcript": transcript, "evidence": evidence},
        )
        assessments = [x.signed(s, "assessment") for s in x.sites]
        reports = aggregate_evidence(x, assessments, model_digest, transcript)
        self.check_corroboration(model_digest, reports, evidence)
        release = {
            "model": model_digest,
            "transcript": transcript,
            "assessments": digest(assessments),
        }
        self.announce("release", release)
        if any(x.signed(s, "release") != release for s in x.sites):
            raise ValueError("Aggregate publication requires all three hospital signatures")
        x.put(proposed)
        return proposed


class SecureCoordinator:
    def __init__(self, model, study, folder):
        self.enrollment = roster(Path(os.environ["FHE_ROSTER"]))
        self.parent, self.public = (
            Path(os.environ["FLOWER_BASELINE"]),
            Path(os.environ["FHE_PUBLIC_EXCHANGE"]),
        )
        if (
            self.enrollment["study"] != study
            or self.enrollment["baseline"] != file_hash(self.parent)
            or self.enrollment["rounds"] != int(os.getenv("FLOWER_ROUNDS", "1"))
        ):
            raise ValueError("Flower configuration differs from trusted enrollment")
        self.model, self.folder, self.run = model, Path(folder), self.enrollment["nonce"]
        self.model.load_state_dict(load_file(str(self.parent)), strict=True)

    def combine(self, number, results):
        from flwr.common import ndarrays_to_parameters, parameters_to_ndarrays

        x = exchange(self.enrollment, number, self.parent, self.public, self.folder / str(number))
        updates, _, _, transcript = x.transcript()
        expected = {s: (digest(v), v["samples"]) for s, v in zip(x.sites, updates, strict=True)}
        seen = set()
        for _, result in results:
            site = result.metrics["site"]
            payload = parameters_to_ndarrays(result.parameters)
            if (
                site not in expected
                or site in seen
                or len(payload) != 1
                or payload[0].dtype != np.uint8
                or payload[0].shape != (32,)
                or (payload[0].tobytes().hex(), result.num_examples) != expected[site]
            ):
                raise ValueError("Flower returned an unverified hospital commitment")
            seen.add(site)
        if seen != set(x.sites):
            raise ValueError("Missing authenticated hospital")
        self.parent = approved_model(x, transcript)
        self.model.load_state_dict(load_file(str(self.parent)), strict=True)
        return ndarrays_to_parameters([v.detach().numpy() for v in self.model.parameters()]), {}


class SecureClient:
    def __init__(self, study):
        self.enrollment = roster(Path(os.environ["FHE_ROSTER"]))
        self.parent = Path(os.environ["FLOWER_BASELINE"])
        self.parent_digest = self.enrollment["baseline"]
        self.site = os.environ["HOSPITAL_HOST"].split(".")[0]
        self.public, self.inbox = distinct_roots(
            os.environ["FHE_PUBLIC_EXCHANGE"], os.environ["FHE_SITE_INBOX"]
        )
        if (
            self.site not in self.enrollment["sites"]
            or self.enrollment["study"] != study
            or self.enrollment["baseline"] != file_hash(self.parent)
        ):
            raise ValueError("Worker differs from its enrollment")
        self.next_round = 1

    def receive(self, model, arrays, config, *, evaluate_result=False):
        if file_hash(self.parent) != self.parent_digest:
            raise ValueError("The pinned model was changed after approval")
        if (
            config["round"] != self.next_round
            or config["rounds"] != self.enrollment["rounds"]
            or config["study"] != self.enrollment["study"]
            or config["challenge"] != f"{self.enrollment['nonce']}.{self.next_round}"
        ):
            raise ValueError("Invalid enrolled round")
        if evaluate_result:
            with TemporaryDirectory() as tmp:
                x = exchange(self.enrollment, self.next_round, self.parent, self.public, tmp)
                consents = [x.signed(s, "consent") for s in x.sites]
                if any(c != consents[0] for c in consents):
                    raise ValueError("Disputed aggregate")
                result = approved_model(x, consents[0]["transcript"])
                self.parent_digest = file_hash(result)
                self.parent = x.public / "blobs" / self.parent_digest
            self.next_round += 1
        approved = load_file(str(self.parent))
        for (name, _), array in zip(model.named_parameters(), arrays, strict=True):
            expected = approved[name].numpy()
            if array.dtype != expected.dtype or not np.array_equal(array, expected):
                raise ValueError("Coordinator model differs from the authorized baseline")
        # Also restore the approved normalization buffers before training or evaluation.
        model.load_state_dict(approved, strict=True)

    def submit(self, model, inventory, number):
        if file_hash(self.parent) != self.parent_digest:
            raise ValueError("The pinned model was changed during training")
        with TemporaryDirectory() as folder:
            x = exchange(self.enrollment, number, self.parent, self.public, folder)
            state = load_file(str(self.parent))
            for name, value in model.named_parameters():
                state[name] = value
            candidate = Path(folder) / "candidate"
            save_model_state(
                state, candidate, "resnet18", "unet", inventory["samples"], metadata(inventory)
            )
            publish(candidate, self.inbox / x.session / "candidate.safetensors")
            update = x.signed(self.site, "update")
            if (
                update["candidate"] != file_hash(candidate)
                or update["samples"] != inventory["samples"]
            ):
                raise ValueError("Hospital approved a different local candidate")
            return (
                [np.frombuffer(bytes.fromhex(digest(update)), dtype=np.uint8)],
                update["samples"],
                {"site": self.site},
            )

    def save_result(self, destination):
        if (
            self.next_round != self.enrollment["rounds"] + 1
            or file_hash(self.parent) != self.parent_digest
        ):
            raise ValueError("No verified final checkpoint available")
        publish(self.parent, destination)


def release_receipt(context, candidate, folder):
    """Recheck the signed history independently of the training worker before portal release."""
    enrollment = roster(Path(os.environ["FHE_ROSTER"]))
    if (
        enrollment["study"] != context["study"]
        or enrollment["policy"] != context["policy"]
        or (
            "poisoning_profile" in context
            and enrollment.get("poisoning_profile") != context["poisoning_profile"]
        )
        or context["profile"] != PROFILE
    ):
        raise ValueError("Portal job differs from enrolled study")
    parent = enrollment["baseline"]
    for number in range(1, enrollment["rounds"] + 1):
        x = Exchange(
            enrollment,
            number,
            parent,
            os.environ["FHE_PUBLIC_EXCHANGE"],
            folder / str(number),
            timeout=int(os.getenv("FHE_TIMEOUT_SECONDS", "3600")),
        )
        approvals = [x.signed(s, "release") for s in x.sites]
        first = approvals[0]
        assessments = [x.signed(s, "assessment") for s in x.sites]
        if (
            any(v != first for v in approvals)
            or first["assessments"] != digest(assessments)
            or any(x.signed(s, "consent") != {"transcript": first["transcript"]} for s in x.sites)
        ):
            raise ValueError("Invalid signed release history")
        reports = aggregate_evidence(x, assessments, first["model"], first["transcript"])
        if release_decision(reports) != "approved":
            raise ValueError("Independent holdouts rejected the signed final aggregate")
        parent = first["model"]
    if file_hash(candidate) != parent:
        raise ValueError("Submitted file differs from the signed final aggregate")
    counts = [x.signed(s, "update")["samples"] for s in x.sites]
    if any(type(n) is not int or not 1 <= n <= 1_000_000 for n in counts):
        raise ValueError("Invalid final hospital sample count")
    result = {
        "decision": "approved",
        "digest": parent,
        "baseline": enrollment["baseline"],
        "policy": enrollment["policy"],
        "sites": reports,
        "samples": sum(counts),
        "secure_round": x.session,
    }
    if "poisoning_profile" in enrollment:
        result["poisoning_profile"] = enrollment["poisoning_profile"]
    return result


def peer():
    enrollment = roster(Path(os.environ["FHE_ROSTER"]))
    site = os.environ["REVIEW_SITE"]
    if site not in enrollment["sites"]:
        raise ValueError("Unknown hospital authority")
    public, review, state, inbox = distinct_roots(
        *(
            os.environ[k]
            for k in (
                "FHE_PUBLIC_EXCHANGE",
                "FHE_REVIEW_EXCHANGE",
                "FHE_SITE_STATE",
                "FHE_SITE_INBOX",
            )
        )
    )
    parent, root = Path(os.environ["FLOWER_BASELINE"]), Path(os.environ["REVIEW_ROOT"])
    model = network()
    expected = enrollment["baseline"]
    for number in range(1, enrollment["rounds"] + 1):
        with TemporaryDirectory(dir=state) as folder:
            if file_hash(parent) != expected:
                raise ValueError("Hospital baseline integrity failed")
            x = exchange(enrollment, number, parent, public, folder)
            model.load_state_dict(load_file(str(parent)), strict=True)
            approved = HospitalPeer(x, site, state, inbox, review, root, parent, model).run()
            expected = file_hash(approved)
            parent = x.public / "blobs" / expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("plan", help="Estimate encrypted round file sizes for the study model")
    init = commands.add_parser("identity", help="Create this hospital's signing identity")
    init.add_argument("state", type=Path)
    register = commands.add_parser("enroll", help="Pin three hospital keys, baseline and policies")
    register.add_argument("output", type=Path)
    register.add_argument("--study", required=True)
    register.add_argument("--baseline", type=Path, required=True)
    register.add_argument("--policy", default="v1")
    register.add_argument("--poisoning-profile", choices=("v2", "v3"))
    register.add_argument("--rounds", type=int, default=1)
    register.add_argument(
        "--hospital",
        nargs=3,
        action="append",
        required=True,
        metavar=("SITE", "PUBLIC_KEY", "POLICY_JSON"),
    )
    commands.add_parser("peer", help="Run the authorized reviewer at this hospital")
    args = parser.parse_args()
    if args.action == "plan":
        print(json.dumps(model_plan(), indent=2))
    elif args.action == "peer":
        peer()
    elif args.action == "identity":
        args.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        crypto("identity", args.state / "signing.key", args.state / "signing.pub")
    else:
        if len(args.hospital) != 3:
            parser.error("enroll exactly three hospitals")
        enroll(
            args.output,
            args.study,
            args.baseline,
            args.policy,
            [(s, Path(k), Path(p)) for s, k, p in args.hospital],
            args.rounds,
            poisoning_profile=args.poisoning_profile,
        )


if __name__ == "__main__":
    main()
