"""Render the production Compose roles with synthetic paths, without starting services."""

import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "deploy/hospital"


class SecureDeploymentTests(unittest.TestCase):
    def test_role_mounts_and_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            empty_env = root / "empty.env"
            empty_env.touch()
            files = [*ROOT.glob("compose*.yaml"), *DEPLOY.glob("*.yaml")]
            names = set(
                re.findall(
                    r"\$\{([A-Z_0-9]+):\?", "\n".join(p.read_text(encoding="utf-8") for p in files)
                )
            )
            env = dict(os.environ)
            env.update({k: "synthetic" for k in names})
            for name in names:
                if name.endswith("_DIR") or name in {"SITE_STATE", "SITE_DATA"}:
                    env[name] = (root / name).as_posix()
            env.update(FHE_BIND_ADDRESS="127.0.0.1", FLOWER_ADDRESS="study.test:8080")

            def rendered(*configs):
                command = [
                    "docker",
                    "compose",
                    "--project-directory",
                    str(ROOT),
                    "--env-file",
                    str(empty_env),
                    "--profile",
                    "federation",
                ]
                for config in configs:
                    command.extend(["-f", str(config)])
                result = subprocess.run(
                    [*command, "config", "--format", "json"],
                    env=env,
                    capture_output=True,
                    check=True,
                )
                return json.loads(result.stdout)["services"]

            central = rendered(ROOT / "compose.yaml", DEPLOY / "secure-coordinator.yaml")
            worker = rendered(DEPLOY / "node.yaml", DEPLOY / "secure-worker.yaml")["worker"]
            evaluator = rendered(DEPLOY / "secure-evaluator.yaml")["evaluator"]

        def mounts(service):
            return {v["target"]: bool(v.get("read_only")) for v in service["volumes"]}

        self.assertEqual(central["portal"]["environment"]["FEDERATION_REQUIRE_FHE"], "1")
        for service in (worker, central["flower"]):
            self.assertEqual(service["environment"]["FLOWER_DEMO_INSECURE"], "0")
            self.assertTrue(mounts(service)["/enrolled"])
        self.assertTrue(mounts(central["model-release"])["/exchange"])
        self.assertFalse(mounts(worker)["/inbox"])
        self.assertTrue(mounts(evaluator)["/inbox"])
        self.assertTrue(mounts(evaluator)["/validation"])
        self.assertFalse(mounts(evaluator)["/authority"])
        self.assertFalse(mounts(evaluator)["/review-exchange"])
        for service in (central["flower"], central["model-release"], worker):
            self.assertFalse(
                {"/authority", "/validation", "/review-exchange"} & mounts(service).keys()
            )
        self.assertNotIn("/inbox", mounts(central["flower"]))
        self.assertNotIn("/inbox", mounts(central["model-release"]))
        self.assertNotIn("/flower-tls", mounts(worker))
