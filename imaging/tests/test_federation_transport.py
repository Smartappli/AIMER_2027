"""Run one real Flower gRPC round with separate hospital processes and local image pairs."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def run_site(role, directory):
    import torch

    from atelier_ml import federation

    def model():
        torch.manual_seed(42)
        return torch.nn.Conv2d(3, 1, 1)

    torch.set_num_threads(1)
    if role == "coordinator":
        federation.network = model
        federation.coordinate()
        return
    name = os.environ["FLOWER_STUDY"]
    progress = []
    site = federation.Site(
        model(),
        federation.dataset_at_site(directory, name),
        name,
        1,
        lambda done, total: progress.append([done, total]),
    )

    def digest():
        return hashlib.sha256(b"".join(v.tobytes() for v in site.get_parameters({}))).hexdigest()

    initial = digest()
    federation.launch_site(site)
    (directory / "result.json").write_text(json.dumps([initial, digest(), progress]))


class FederationTransportTests(unittest.TestCase):
    def test_two_hospitals_train_on_their_own_images_and_receive_the_same_aggregate(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            address = f"127.0.0.1:{sock.getsockname()[1]}"
        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT),
            "FLOWER_STUDY": "test-study",
            "FLOWER_ADDRESS": address,
            "FLOWER_LISTEN": address,
            "FLOWER_SITES": "2",
            "FLOWER_ROUNDS": "1",
            "FLOWER_DEMO_INSECURE": "1",
            "FLWR_TELEMETRY_ENABLED": "0",
            "NO_ALBUMENTATIONS_UPDATE": "1",
            "OMP_NUM_THREADS": "1",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            processes = {}
            try:
                for index, role in enumerate(("coordinator", "alpha", "beta")):
                    site = root / role
                    site.mkdir()
                    if index:
                        Image.new("L", (64, 64), index * 75).save(site / "image.png")
                        Image.new("L", (64, 64), (index - 1) * 255).save(site / "mask.png")
                        (site / "manifest.json").write_text(
                            json.dumps(
                                {
                                    "study": "test-study",
                                    "cases": [{"image": "image.png", "mask": "mask.png"}],
                                }
                            )
                        )
                    with (site / "service.log").open("wb") as stream:
                        processes[role] = subprocess.Popen(
                            [sys.executable, __file__, role, str(site)],
                            env=env,
                            cwd=ROOT,
                            stdout=stream,
                            stderr=subprocess.STDOUT,
                        )
                for role, process in processes.items():
                    code = process.wait(timeout=120)
                    self.assertEqual(
                        code, 0, (root / role / "service.log").read_text(errors="replace")[-1800:]
                    )
                alpha, beta = [
                    json.loads((root / name / "result.json").read_text())
                    for name in ("alpha", "beta")
                ]
                self.assertEqual(alpha[1], beta[1])
                self.assertNotEqual(alpha[0], alpha[1])
                self.assertEqual(alpha[2][-1], [2, 2])
                self.assertEqual(beta[2][-1], [2, 2])
            finally:
                for process in processes.values():
                    if process.poll() is None:
                        process.terminate()
                    process.wait(timeout=15)


if __name__ == "__main__":
    run_site(sys.argv[1], Path(sys.argv[2]))
