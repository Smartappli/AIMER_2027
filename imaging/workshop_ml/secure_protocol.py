"""Authenticated public exchange and three-party BGV operations for a study round."""

import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
import time
from pathlib import Path

from .quality_data import file_hash

DIGEST = re.compile(r"[a-f0-9]{64}")
SITE = re.compile(r"[a-z0-9][a-z0-9-]{0,49}")


def canonical(value):
    return json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def protocol_profile(coordinates):
    """Read the installed helper's public profile for a fixed number of coordinates."""
    profile = json.loads(
        subprocess.check_output(
            [os.environ.get("AIMER_FHE_BIN", "aimer-fhe"), "profile", str(coordinates)]
        )
    )
    if profile["packing"]["coordinates"] != coordinates:
        raise ValueError("Helper profile does not match the coordinate count")
    return profile


def crypto(operation, *files):
    try:
        subprocess.run(
            [os.environ.get("AIMER_FHE_BIN", "aimer-fhe"), operation, *map(str, files)], check=True
        )
    except subprocess.CalledProcessError as exc:
        if operation == "verify" and exc.returncode == 2:
            raise ValueError("Invalid hospital signature") from exc
        raise


def small(path, limit=1 << 20):
    with path.open("rb") as stream:
        body = stream.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Oversized secure aggregation message")
    return body


def publish(source, target):
    """Atomic no-clobber publication, including across filesystem boundaries."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out:
        temp = Path(out.name)
    try:
        shutil.copyfile(source, temp)
        # Setgid exchange directories are provisioned with a role-specific group and
        # inheritable ACL. A temporary file starts owner-only even on those mounts.
        if os.name == "posix" and target.parent.stat().st_mode & stat.S_ISGID:
            temp.chmod(0o640)
        try:
            os.link(temp, target)
        except FileExistsError:
            if file_hash(temp) != file_hash(target):
                raise ValueError("Conflicting immutable round artifact") from None
    finally:
        temp.unlink(missing_ok=True)


def roster(path):
    value = json.loads(small(path))
    sites = value["sites"]
    if (
        not (
            (value.get("version") == 1 and "poisoning_profile" not in value)
            or (value.get("version") == 2 and value.get("poisoning_profile") in ("v2", "v3"))
        )
        or not SITE.fullmatch(value["study"])
        or not DIGEST.fullmatch(value["nonce"])
        or not DIGEST.fullmatch(value["baseline"])
        or not SITE.fullmatch(value["policy"])
        or type(value["rounds"]) is not int
        or not 1 <= value["rounds"] <= 100
        or len(sites) != 3
        or any(
            not SITE.fullmatch(s) or not DIGEST.fullmatch(v["policy_digest"])
            for s, v in sites.items()
        )
    ):
        raise ValueError("Invalid trusted three-hospital study roster")
    keys = [base64.b64decode(v["public_key"], validate=True) for v in sites.values()]
    if len(set(keys)) != 3 or any(len(key) != 1952 for key in keys):
        raise ValueError("Each hospital needs a distinct pinned ML-DSA-65 public key")
    return value


class Exchange:
    def __init__(self, enrollment, number, baseline, public, local, *, timeout=3600):
        if not 1 <= number <= enrollment["rounds"] or not DIGEST.fullmatch(baseline):
            raise ValueError("Unexpected secure round")
        if number == 1 and baseline != enrollment["baseline"]:
            raise ValueError("The study baseline differs from enrollment")
        self.enrollment = enrollment
        self.sites = sorted(enrollment["sites"])
        self.number = number
        self.baseline = baseline
        self.session = digest(["AIMER-BGV-3-of-3-v1", digest(enrollment), number, baseline])
        self.public = Path(public) / self.session
        self.local = Path(local)
        self.local.mkdir(parents=True, exist_ok=True)
        self.public.mkdir(parents=True, exist_ok=True)
        self.deadline = time.monotonic() + timeout
        self.seed = self.local / "crs"
        self.seed.write_bytes(bytes.fromhex(self.session))
        for site in self.sites:
            key = base64.b64decode(enrollment["sites"][site]["public_key"], validate=True)
            (self.local / (site + ".pub")).write_bytes(key)

    def wait(self, path):
        while True:
            for site in self.sites:
                abort = self.public / f"{site}.quarantine.json"
                if abort.is_file():
                    self.read(abort, site, "quarantine")
                    raise ValueError("A hospital quarantined this round")
            if path.is_file():
                return path
            if time.monotonic() >= self.deadline:
                raise TimeoutError("Three-hospital secure round timed out")
            time.sleep(0.15)

    def read(self, path, site, stage):
        item = json.loads(small(path))
        if not isinstance(item, dict) or not isinstance(item.get("signature"), str):
            raise ValueError("Invalid signed round envelope")
        message = item.get("message")
        if (
            not isinstance(message, dict)
            or not isinstance(message.get("payload"), dict)
            or (message.get("session"), message.get("site"), message.get("stage"))
            != (self.session, site, stage)
        ):
            raise ValueError("Invalid signed round context")
        with tempfile.TemporaryDirectory(dir=self.local) as folder:
            body, sig = Path(folder) / "body", Path(folder) / "signature"
            body.write_bytes(canonical(message))
            sig.write_bytes(base64.b64decode(item["signature"], validate=True))
            crypto("verify", self.local / (site + ".pub"), body, sig)
        return message["payload"]

    def signed(self, site, stage, scope=None):
        path = (scope or self.public) / f"{site}.{stage}.json"
        return self.read(self.wait(path), site, stage)

    def announce(self, site, key, stage, payload, scope=None):
        message = {"session": self.session, "site": site, "stage": stage, "payload": payload}
        target = (scope or self.public) / f"{site}.{stage}.json"
        if target.exists():
            if self.read(target, site, stage) != payload:
                raise ValueError("Conflicting hospital decision")
            return
        with tempfile.TemporaryDirectory(dir=self.local) as folder:
            body, sig = Path(folder) / "body", Path(folder) / "sig"
            body.write_bytes(canonical(message))
            crypto("sign", key, body, sig)
            crypto("verify", self.local / (site + ".pub"), body, sig)
            body.write_bytes(
                canonical(
                    {"message": message, "signature": base64.b64encode(sig.read_bytes()).decode()}
                )
            )
            publish(body, target)

    def put(self, source, scope=None):
        checksum = file_hash(source)
        publish(source, (scope or self.public) / "blobs" / checksum)
        return checksum

    def get(self, checksum, scope=None):
        if not isinstance(checksum, str) or not DIGEST.fullmatch(checksum):
            raise ValueError("Invalid artifact digest")
        local = self.local / ("blob-" + checksum)
        if not local.is_file():
            shutil.copyfile(self.wait((scope or self.public) / "blobs" / checksum), local)
            if file_hash(local) != checksum:
                local.unlink()
                raise ValueError("Federated artifact integrity failed")
        return local

    def collective(self):
        output = self.local / "collective.pub"
        shares = [self.get(self.signed(site, "setup")["share"]) for site in self.sites]
        if len(set(shares)) != 3:
            raise ValueError("Repeated hospital key share")
        crypto("collect-key", self.seed, *shares, output)
        return output

    def transcript(self):
        from .averaging import capped_weights

        updates = [self.signed(site, "update") for site in self.sites]
        for update in updates:
            if type(update["samples"]) is not int or not 1 <= update["samples"] <= 1000000:
                raise ValueError("Invalid approved sample count")
            if any(
                not DIGEST.fullmatch(update[k]) for k in ("cipher", "candidate", "reviews", "key")
            ):
                raise ValueError("Invalid contribution binding")
            if (update["key"], update["reviews"]) != (updates[0]["key"], updates[0]["reviews"]):
                raise ValueError("Hospital key or review commitments disagree")
        if len({v["cipher"] for v in updates}) != 3:
            raise ValueError("Duplicate encrypted contribution")
        weights = capped_weights([v["samples"] for v in updates])
        result = self.local / "weighted.sum"
        crypto(
            "sum", ",".join(map(str, weights)), *[self.get(v["cipher"]) for v in updates], result
        )
        transcript = digest([self.session, updates, weights, file_hash(result)])
        return updates, weights, result, transcript


def enroll(output, study, baseline, policy, hospitals, rounds=1, *, poisoning_profile=None):
    data = {
        "version": 1,
        "study": study,
        "baseline": file_hash(baseline),
        "policy": policy,
        "nonce": secrets.token_hex(32),
        "rounds": rounds,
        "sites": {
            name: {
                "public_key": base64.b64encode(small(key, 1952)).decode(),
                "policy_digest": file_hash(rules),
            }
            for name, key, rules in hospitals
        },
    }
    if poisoning_profile is not None:
        # Older peers must refuse an enrollment whose selected rule they cannot attest.
        data.update(version=2, poisoning_profile=poisoning_profile)
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder) / "roster.json"
        temp.write_bytes(canonical(data))
        roster(temp)
        publish(temp, output)
