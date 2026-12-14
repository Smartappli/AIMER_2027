"""Exercise the real CLI on a disposable Linux Docker host with a synthetic tenant."""

import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import httpx

from tools import hospital_handover, hospital_updates
from tools import install_hospital as installer


def open_workshop(config, credentials):
    with httpx.Client(
        base_url=f"http://127.0.0.1:{config['port']}",
        headers={"Host": f"{config['host']}:{config['port']}"},
        timeout=30,
        trust_env=False,
    ) as client:
        client.get("/connexion/").raise_for_status()
        response = client.post(
            "/connexion/",
            data={
                "username": config["owner"],
                "password": credentials["owner-password"],
                "csrfmiddlewaretoken": client.cookies["csrftoken"],
                "next": "/workshop/",
            },
        )
        if response.status_code != 302 or response.headers.get("location") != "/workshop/":
            raise RuntimeError(f"Owner sign-in failed (HTTP {response.status_code})")
        page = client.get("/workshop/").raise_for_status()
        if page.status_code != 200 or "text/html" not in page.headers.get("content-type", ""):
            raise RuntimeError("The workshop did not return an HTML page")
    print("Owner signed in and opened the workshop", flush=True)


def marker(run, *, create=False):
    """Distinguish a real recovery from an empty reinitialization with identical accounts."""
    statement = (
        "CREATE TABLE public.recovery_probe AS SELECT 42 AS value"
        if create
        else "SELECT 1 / ((SELECT count(*) FROM public.recovery_probe WHERE value = 42)::int)"
    )
    run(
        "exec", "-T", "postgres", "psql", "-U", "postgres", "-v", "ON_ERROR_STOP=1", "-c", statement
    )
    code = """
from django.conf import settings
from website.storage import client
s3 = client().raw
item = dict(Bucket=settings.OBJECT_BUCKET, Key="rehearsal/synthetic.txt")
if CREATE:
    for body in (b"one", b"two"):
        s3.put_object(**item, Body=body)
versions = s3.list_object_versions(Bucket=item["Bucket"], Prefix=item["Key"])["Versions"]
bodies = {s3.get_object(**item, VersionId=v["VersionId"])["Body"].read() for v in versions}
if len(versions) != 2 or bodies != {b"one", b"two"}:
    raise RuntimeError("Object version mismatch")
"""
    run(
        "exec",
        "-T",
        "portal",
        "python",
        "manage.py",
        "shell",
        "-c",
        code.replace("CREATE", str(create)),
    )


def recover(root, state, config, credentials):
    """Rehearse handover with the same checkout, without pretending to verify a release."""
    upgrade = root / "upgrade"
    upgrade.mkdir(mode=0o700)
    clone = upgrade / "site"
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=installer.ROOT, text=True
    ).strip()
    journal = hospital_handover.Journal(state, upgrade, commit)

    def run_checkout(python, site, *action):
        subprocess.run(
            [python, "-m", "tools.install_hospital", "--directory", str(site), *action],
            cwd=installer.ROOT,
            check=True,
        )

    try:
        with (
            installer.exclusive_change(state),
            patch.object(hospital_updates, "candidate", run_checkout),
        ):
            hospital_updates.handover(sys.executable, state, upgrade, False, installer, journal)
        installer.main(["--directory", str(state), "update", "status", str(upgrade)])
        recovered = journal.checked_candidate()
        open_workshop(recovered, credentials)
        marker(installer.compose(clone, recovered))
    finally:
        if (clone / installer.CONFIG).is_file():
            recovered = hospital_handover.project(clone)
            if recovered["project"] == config["project"]:
                raise RuntimeError("Recovery must use an independent project")
            installer.compose(clone, recovered)("--profile", "*", "down", "--volumes")


def prepare(state):
    args = ["--directory", str(state)]
    installer.main([*args, "doctor"])
    installer.main(
        [
            *args,
            "standalone",
            "--site",
            "rehearsal",
            "--domain",
            "localhost",
            "--name",
            "Synthetic Hospital",
            "--owner-email",
            "owner@example.org",
            "--admin-email",
            "admin@example.org",
            "--configure-only",
        ]
    )
    config = json.loads((state / installer.CONFIG).read_text(encoding="utf-8"))
    return args, config, installer.vault.credentials(state, config)


def offline_install(root, state):
    print("Testing installation from transferred Docker images", flush=True)
    kit = root / "transfer"
    installer.main(["--directory", str(state), "offline", "export", str(kit)])
    checksum = hashlib.sha256((kit / "offline.json").read_bytes()).hexdigest()
    fresh = root / "offline"
    args, config, credentials = prepare(fresh)
    installer.main([*args, "offline", "import", str(kit), "--sha256", checksum])
    run = installer.compose(fresh, config)
    try:
        installer.main([*args, "up"])
        installer.main([*args, "check"])
        open_workshop(config, credentials)
    finally:
        run("--profile", "*", "down", "--volumes")


def exercise(root):
    state = root / "hospital"
    args, config, credentials = prepare(state)
    run = installer.compose(state, config)
    try:
        for phase in ("first installation", "restart"):
            print(f"Testing {phase}", flush=True)
            installer.main([*args, "up"])
            installer.main([*args, "check"])
            if config != json.loads((state / installer.CONFIG).read_text(encoding="utf-8")):
                raise RuntimeError("Installation identity changed")
            if credentials != installer.vault.credentials(state, config):
                raise RuntimeError("Credentials changed")
            open_workshop(config, credentials)
            marker(run, create=phase == "first installation")
            installer.main([*args, "stop"])
        recover(root, state, config, credentials)
        offline_install(root, state)
    finally:
        # Only the randomly named project created above belongs to this rehearsal.
        run("--profile", "*", "down", "--volumes")


def main():
    with tempfile.TemporaryDirectory(prefix="aimer-rehearsal-") as directory:
        root = Path(directory).resolve()
        key = root / "operator.key"
        with open(key, "xb", opener=installer.private_opener) as output:
            output.write(secrets.token_bytes(32))
        with patch.dict(os.environ, AIMER_INSTALLER_KEY_FILE=str(key)):
            exercise(root)


if __name__ == "__main__":
    main()
