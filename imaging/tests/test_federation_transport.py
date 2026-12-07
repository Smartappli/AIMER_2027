import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from syft_core.permissions import PermissionRule
from syft_flwr.utils import create_temp_client

ROOT = Path(__file__).resolve().parents[1]


class SyftTransportTests(unittest.TestCase):
    def test_datasite_permission_pattern_is_scoped_to_its_directory(self):
        rule = PermissionRule.from_rule_dict(
            Path("alpha"), {"path": "**/*.bin", "user": "*", "permissions": ["read"]}, 0
        )
        self.assertTrue(rule.filepath_matches_rule_path(Path("alpha/round/weights.bin"))[0])
        self.assertFalse(rule.filepath_matches_rule_path(Path("beta/round/weights.bin"))[0])
        self.assertFalse(rule.filepath_matches_rule_path(Path("alpha/round/data.png"))[0])

    def test_encrypted_two_site_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            spool = root / "syftbox"
            spool.mkdir()
            env = {
                **os.environ,
                "PYTHONPATH": str(ROOT),
                "FLOWER_STUDY": "test-segmentation",
                "SYFT_DATASITES": "alpha@example.org,beta@example.org",
                "SYFT_AGGREGATOR": "central@example.org",
                "SYFT_FLWR_ENCRYPTION_ENABLED": "true",
                "SYFT_TIMEOUT": "45",
                "FLOWER_ROUNDS": "1",
                "NO_ALBUMENTATIONS_UPDATE": "1",
                "OMP_NUM_THREADS": "1",
                "PYTHONIOENCODING": "utf-8",
            }
            processes = []
            try:
                for idx, role in enumerate(("alpha", "beta", "central")):
                    email = role + "@example.org"
                    client = create_temp_client(email, spool)
                    site_dir = root / role
                    site_dir.mkdir()
                    pixels = np.full((64, 64), 50 + idx * 60, dtype=np.uint8)
                    Image.fromarray(pixels).save(site_dir / "img.png")
                    Image.fromarray((pixels > 70).astype("uint8")).save(site_dir / "mask.png")
                    (site_dir / "manifest.json").write_text(
                        json.dumps(
                            {
                                "study": env["FLOWER_STUDY"],
                                "cases": [{"image": "img.png", "mask": "mask.png"}],
                            }
                        )
                    )
                    per_site = {
                        **env,
                        "SITE_ROLE": role,
                        "SYFTBOX_CLIENT_CONFIG_PATH": str(client.config_path),
                        "FEDERATION_DATA_DIR": str(site_dir),
                        "SITE_OUTPUT": str(site_dir / "result.json"),
                    }
                    with (site_dir / "service.log").open("wb") as stream:
                        processes.append(
                            subprocess.Popen(
                                [sys.executable, str(ROOT / "tests" / "syft_site_process.py")],
                                cwd=ROOT,
                                env=per_site,
                                stdout=stream,
                                stderr=subprocess.STDOUT,
                            )
                        )
                    if role == "beta":
                        # Only start the aggregator once both sites have bootstrapped their public keys.
                        from syft_crypto import did_path

                        end = time.monotonic() + 70
                        while (
                            not all(
                                did_path(client, r + "@example.org").exists()
                                for r in ("alpha", "beta")
                            )
                            and time.monotonic() < end
                        ):
                            if any(p.poll() is not None for p in processes):
                                break
                            time.sleep(0.2)
                for role, process in zip(("alpha", "beta", "central"), processes, strict=True):
                    try:
                        code = process.wait(timeout=100)
                    except subprocess.TimeoutExpired:
                        self.fail((root / role / "service.log").read_text(errors="replace")[-3500:])
                    self.assertEqual(
                        code, 0, (root / role / "service.log").read_text(errors="replace")[-3500:]
                    )
                alpha, beta = [
                    json.loads((root / r / "result.json").read_text()) for r in ("alpha", "beta")
                ]
                self.assertEqual(alpha["digest"], beta["digest"])
                self.assertEqual(alpha["updates"][-1], [2, 2])
                self.assertFalse(any(spool.rglob("*.png")))
            finally:
                for process in processes:
                    if process.poll() is None:
                        process.terminate()
                    process.wait(timeout=15)
