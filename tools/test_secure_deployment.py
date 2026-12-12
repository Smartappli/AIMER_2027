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
            env.update(
                QDRANT_API_KEY="test-catalog",
                WORKSPACE_QDRANT_API_KEY="test-private",
                KNOWLEDGE_DB_PASSWORD="test-admin",
                KNOWLEDGE_APP_PASSWORD="test-common",
            )
            overrides = ("MODEL_REVIEW_SITES", "HOSPITAL_WORKER_TOKENS", "REVIEW_ENDPOINTS")
            for variable in overrides:
                env.pop(variable, None)
            for name in names:
                if name.endswith("_DIR") or name in {"SITE_STATE", "SITE_DATA"}:
                    env[name] = (root / name).as_posix()
            env.update(FHE_BIND_ADDRESS="127.0.0.1", FLOWER_ADDRESS="study.test:8080")

            def rendered(*configs, profile="federation"):
                command = [
                    "docker",
                    "compose",
                    "--project-directory",
                    str(ROOT),
                    "--env-file",
                    str(empty_env),
                    "--profile",
                    profile,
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
            migrations = central["migrate"]["depends_on"]
            self.assertEqual(
                migrations["portal-db-roles"]["condition"], "service_completed_successfully"
            )
            for consumer in ("portal", "object-gateway"):
                self.assertEqual(
                    central[consumer]["depends_on"]["migrate"]["condition"],
                    "service_completed_successfully",
                )
            for service in ("pdf-parser", "workspace-qdrant"):
                self.assertNotIn(service, migrations)
                self.assertNotIn(service, central["object-gateway"]["depends_on"])
                self.assertEqual(
                    central["portal"]["depends_on"][service]["condition"], "service_healthy"
                )
            self.assertEqual(
                central["portal"]["environment"]["WORKSPACE_QDRANT_API_KEY"], "test-private"
            )
            self.assertNotIn("QDRANT_API_KEY", central["portal"]["environment"])
            self.assertEqual(central["knowledge"]["environment"]["QDRANT_API_KEY"], "test-catalog")
            self.assertNotIn("workspace-index", central["knowledge"]["networks"])
            self.assertEqual(set(central["workspace-qdrant"]["networks"]), {"workspace-index"})
            demo_sites = {"alpha", "beta", "gamma"}
            for service in ("portal", "object-gateway", "migrate"):
                self.assertEqual(central[service]["user"], "65532:65532")
                self.assertEqual(central[service]["cap_drop"], ["ALL"])
            parser = central["pdf-parser"]
            self.assertEqual(parser["network_mode"], "none")
            self.assertTrue(parser["read_only"])
            self.assertEqual(parser["user"], "65532:65532")
            self.assertEqual(parser["cap_drop"], ["ALL"])
            self.assertFalse(parser.get("environment"))
            self.assertFalse(parser.get("secrets"))
            self.assertEqual([v["target"] for v in parser["volumes"]], ["/run/aimer-pdf"])
            self.assertEqual(central["portal"]["environment"]["PGUSER"], "aimer_portal")
            self.assertEqual(central["object-gateway"]["environment"]["PGUSER"], "aimer_portal")
            self.assertEqual(central["migrate"]["environment"]["PGUSER"], "postgres")
            catalogue = rendered(ROOT / "compose.knowledge.yaml", profile="*")
            for service in (
                "knowledge",
                "catalog-publish",
                "literature-watch",
                "document-indexer",
                "athena-import",
                "knowledge-graph-index",
            ):
                database_env = catalogue[service]["environment"]
                self.assertEqual(database_env["PGUSER"], "aimer_kb_app")
                self.assertEqual(database_env["PGPASSWORD"], "test-common")
                self.assertEqual(database_env["KNOWLEDGE_SCHEMA_MANAGED"], "1")
                self.assertNotIn("test-admin", database_env.values())
            self.assertEqual(
                catalogue["knowledge-db-roles"]["environment"]["PGPASSWORD"], "test-admin"
            )
            self.assertEqual(
                set(json.loads(central["portal"]["environment"]["HOSPITAL_WORKER_TOKENS"])),
                demo_sites,
            )
            self.assertEqual(
                set(json.loads(central["model-release"]["environment"]["REVIEW_ENDPOINTS"])),
                demo_sites,
            )
            self.assertEqual(
                central["portal"]["environment"]["MODEL_REVIEW_SITES"], "alpha,beta,gamma"
            )
            institutions = ("north-hospital", "university-centre", "research-clinic")
            workers = {s.replace("-", "_"): f"test-worker-{i}" for i, s in enumerate(institutions)}
            reviewers = {
                s: {"url": f"https://{s}.example", "token": f"test-review-{i}"}
                for i, s in enumerate(institutions)
            }
            env.update(
                MODEL_REVIEW_SITES=",".join(institutions),
                HOSPITAL_WORKER_TOKENS=json.dumps(workers),
                REVIEW_ENDPOINTS=json.dumps(reviewers),
            )
            enrolled = rendered(ROOT / "compose.yaml", DEPLOY / "secure-coordinator.yaml")
            self.assertEqual(
                json.loads(enrolled["portal"]["environment"]["HOSPITAL_WORKER_TOKENS"]), workers
            )
            self.assertEqual(
                enrolled["portal"]["environment"]["MODEL_REVIEW_SITES"].split(","),
                list(institutions),
            )
            self.assertEqual(
                json.loads(enrolled["model-release"]["environment"]["REVIEW_ENDPOINTS"]), reviewers
            )
            env["MLFLOW_TRACKING_TOKEN"] = "synthetic-worker-tracking-token"
            worker = rendered(DEPLOY / "node.yaml", DEPLOY / "secure-worker.yaml")["worker"]
            self.assertEqual(
                worker["environment"]["MLFLOW_TRACKING_TOKEN"], env["MLFLOW_TRACKING_TOKEN"]
            )
            env.pop("MLFLOW_TRACKING_TOKEN")
            hospital = rendered(DEPLOY / "secure-evaluator.yaml")
            evaluator = hospital["evaluator"]
            dispatcher = hospital["evaluator-alerts"]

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
        self.assertIn("evaluator-alerts", evaluator["depends_on"])
        self.assertEqual(dispatcher["restart"], "unless-stopped")
        self.assertEqual(mounts(dispatcher), {"/audit": False})
        audit_volume = dispatcher["volumes"][0]["source"]
        self.assertIn(audit_volume, [v["source"] for v in evaluator["volumes"]])
        self.assertNotIn(audit_volume, [v["source"] for v in central["model-release"]["volumes"]])
        for service in (central["flower"], central["model-release"], worker):
            self.assertFalse(
                {"/authority", "/validation", "/review-exchange"} & mounts(service).keys()
            )
        self.assertNotIn("/inbox", mounts(central["flower"]))
        self.assertNotIn("/inbox", mounts(central["model-release"]))
        self.assertNotIn("/flower-tls", mounts(worker))
