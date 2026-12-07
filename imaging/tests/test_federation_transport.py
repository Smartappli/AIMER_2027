"""Run one real Flower gRPC round with separate hospital processes and local image pairs."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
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
    (directory / "connecting").touch()
    federation.launch_site(site)
    (directory / "result.json").write_text(json.dumps([initial, digest(), progress]))


class FederationTransportTests(unittest.TestCase):
    def test_three_hospitals_train_on_their_own_images_and_receive_the_same_aggregate(self):
        hospitals = ("alpha", "beta", "gamma")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            address = f"127.0.0.1:{sock.getsockname()[1]}"
        env = {
            **os.environ,
            "PYTHONPATH": str(ROOT),
            "FLOWER_STUDY": "test-study",
            "FLOWER_ADDRESS": address,
            "FLOWER_LISTEN": address,
            "FLOWER_SITES": str(len(hospitals)),
            "FLOWER_ROUNDS": "1",
            "FLOWER_DEMO_INSECURE": "1",
            "FLWR_TELEMETRY_ENABLED": "0",
            "NO_ALBUMENTATIONS_UPDATE": "1",
            "OMP_NUM_THREADS": "1",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            processes = {}

            def wait_until(condition, description):
                deadline = time.monotonic() + 120
                while True:
                    codes = {role: process.poll() for role, process in processes.items()}
                    if any(code not in (0, None) for code in codes.values()) or (
                        time.monotonic() >= deadline
                    ):
                        logs = [
                            f"{role} (exit={code})\n"
                            + (root / role / "service.log").read_text(errors="replace")[-2400:]
                            for role, code in codes.items()
                        ]
                        self.fail(description + "\n" + "\n".join(logs))
                    if condition(codes):
                        return
                    time.sleep(0.1)

            try:
                for index, role in enumerate((*hospitals, "coordinator"), start=1):
                    site = root / role
                    site.mkdir()
                    if role == "coordinator":
                        wait_until(
                            lambda _: all(
                                (root / name / "connecting").exists() for name in processes
                            ),
                            "Hospitals did not reach coordinator startup",
                        )
                    else:
                        Image.new("L", (64, 64), index * 75).save(site / "image.png")
                        mask = Image.new("L", (64, 64))
                        mask.paste(255, (0, 0, index * 16, 64))
                        mask.save(site / "mask.png")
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
                wait_until(
                    lambda codes: all(code == 0 for code in codes.values()),
                    "The Flower round did not complete successfully",
                )
                aggregates = set()
                for name in hospitals:
                    with self.subTest(hospital=name):
                        initial, final, progress = json.loads(
                            (root / name / "result.json").read_text()
                        )
                        self.assertNotEqual(initial, final)
                        self.assertEqual(progress[-1], [2, 2])
                        aggregates.add(final)
                self.assertEqual(len(aggregates), 1)
            finally:
                for process in processes.values():
                    if process.poll() is None:
                        process.terminate()
                for process in processes.values():
                    try:
                        process.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


if __name__ == "__main__":
    run_site(sys.argv[1], Path(sys.argv[2]))
