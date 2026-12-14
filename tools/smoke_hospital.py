"""Exercise the real CLI on a disposable Linux Docker host with a synthetic tenant."""

import json
import os
import secrets
import tempfile
from pathlib import Path
from unittest.mock import patch

import httpx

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


def exercise(root):
    state = root / "hospital"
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
    credentials = installer.vault.credentials(state, config)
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
            installer.main([*args, "stop"])
    finally:
        # Only the randomly named project created above belongs to this rehearsal.
        run("--profile", "setup", "down", "--volumes")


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
