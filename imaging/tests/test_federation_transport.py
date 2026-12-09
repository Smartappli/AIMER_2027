"""Run one real Flower gRPC round with separate hospital processes and local image pairs."""

import hashlib
import ipaddress
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def create_study_certificates(root):
    now = datetime.now(UTC)
    issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Ephemeral test CA")])
    authority = ec.generate_private_key(ec.SECP256R1())
    server = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .issuer_name(issuer)
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(hours=1))
    )
    ca = (
        cert.subject_name(issuer)
        .public_key(authority.public_key())
        .serial_number(x509.random_serial_number())
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(authority, hashes.SHA256())
    )
    leaf = (
        cert.subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
        .public_key(server.public_key())
        .serial_number(x509.random_serial_number())
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),
            critical=False,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(authority, hashes.SHA256())
    )
    (root / "ca.pem").write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    (root / "server.pem").write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    (root / "server.key").write_bytes(
        server.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )


def run_site(role, directory):
    import torch

    from workshop_ml import federation

    def model(*_):
        torch.manual_seed(42)
        return torch.nn.Conv2d(3, 1, 1)

    torch.set_num_threads(1)
    encrypted = bool(os.environ.get("FHE_ROSTER"))
    if encrypted:
        from workshop_ml import secure_round, training

        secure_round.network = training.network = model
    if role == "coordinator":
        from review_fixtures import SITES, segmentation_policies

        from workshop_ml import quality_gate, training, validation

        federation.network = model
        training.network = model
        root = directory.parent
        if not encrypted:
            segmentation_policies(root, model())
        os.environ["REVIEW_ENDPOINTS"] = json.dumps(
            {s: {"url": "http://" + s, "token": "review-" + s} for s in SITES}
        )
        os.environ["FLOWER_SITE_TOKENS"] = json.dumps({s: "train-" + s for s in SITES})

        def local_reviews(context, candidate, parent, sites, folder):
            return {
                s: validation.evaluate(context, candidate, parent, s, root / "review" / s)
                for s in sites
            }

        quality_gate.collect = local_reviews
        federation.coordinate()
        return
    name = os.environ["FLOWER_STUDY"]
    os.environ["HOSPITAL_HOST"] = role + ".localhost"
    os.environ["HOSPITAL_TOKEN"] = "train-" + role
    if encrypted:
        os.environ.update(
            REVIEW_SITE=role,
            REVIEW_ROOT=str(directory.parent / "review" / role),
            FHE_SITE_STATE=str(directory / "authority"),
            FHE_SITE_INBOX=str(directory / "inbox"),
            QUALITY_AUDIT_DB=str(directory / "audit.sqlite3"),
        )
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
    if encrypted:
        with ThreadPoolExecutor(max_workers=1) as pool:
            authority = pool.submit(secure_round.peer)
            federation.launch_site(site)
            authority.result(timeout=90)
        site.secure.save_result(directory / "released.safetensors")
    else:
        federation.launch_site(site)
    (directory / "result.json").write_text(json.dumps([initial, digest(), progress]))


class FederationTransportTests(unittest.TestCase):
    def test_three_hospitals_train_on_their_own_images_and_receive_the_same_aggregate(self):
        self.run_round(False)

    def test_three_hospitals_authorize_encrypted_aggregation(self):
        self.run_round(True)

    def run_round(self, encrypted):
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
            if encrypted:
                import torch
                from review_fixtures import segmentation_policies

                from workshop_ml.secure_protocol import crypto, enroll

                if not shutil.which(os.getenv("AIMER_FHE_BIN", "aimer-fhe")):
                    self.fail(
                        "Build aimer-fhe and set AIMER_FHE_BIN before running the secure transport test"
                    )
                for index, role in enumerate(hospitals, start=1):
                    folder = root / role
                    folder.mkdir()
                    Image.new("L", (64, 64), index * 75).save(folder / "image.png")
                    mask = Image.new("L", (64, 64))
                    mask.paste(255, (0, 0, index * 16, 64))
                    mask.save(folder / "mask.png")
                    (folder / "manifest.json").write_text(
                        json.dumps(
                            {
                                "study": "test-study",
                                "cases": [{"image": "image.png", "mask": "mask.png"}],
                            }
                        )
                    )
                torch.manual_seed(42)
                seed = segmentation_policies(root, torch.nn.Conv2d(3, 1, 1))
                keys = []
                for role in hospitals:
                    directory = root / role / "authority"
                    directory.mkdir()
                    crypto("identity", directory / "signing.key", directory / "signing.pub")
                    policy = root / "review" / role / "v1/unet-resnet18/policy.json"
                    config = json.loads(policy.read_bytes())
                    config["poisoning_profiles"] = {
                        "v3": {"dice": {"two_sites": 0.66, "three_sites": 0.33}}
                    }
                    policy.write_text(json.dumps(config), encoding="utf-8")
                    keys.append(
                        (
                            role,
                            directory / "signing.pub",
                            policy,
                        )
                    )
                enroll(root / "roster", "test-study", seed, "v1", keys, 2, poisoning_profile="v3")
                create_study_certificates(root)
                env.update(
                    FLOWER_CA=str(root / "ca.pem"),
                    FLOWER_DEMO_INSECURE="0",
                    FHE_ROSTER=str(root / "roster"),
                    FLOWER_BASELINE=str(seed),
                    FHE_PUBLIC_EXCHANGE=str(root / "public"),
                    FHE_TIMEOUT_SECONDS="75",
                    FLOWER_ROUNDS="2",
                )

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
                    site.mkdir(exist_ok=True)
                    if role == "coordinator":
                        if encrypted:
                            env.update(
                                FLOWER_CERT=str(root / "server.pem"),
                                FLOWER_KEY=str(root / "server.key"),
                            )
                        wait_until(
                            lambda _: all(
                                (root / name / "connecting").exists() for name in processes
                            ),
                            "Hospitals did not reach coordinator startup",
                        )
                    elif not encrypted:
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
                        role_env = dict(env)
                        if encrypted and role != "coordinator":
                            role_env["FHE_REVIEW_EXCHANGE"] = str(root / "reviewers-only")
                        processes[role] = subprocess.Popen(
                            [sys.executable, __file__, role, str(site)],
                            env=role_env,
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
                        self.assertEqual(progress[-1], [4, 4] if encrypted else [2, 2])
                        aggregates.add(final)
                self.assertEqual(len(aggregates), 1)
                if encrypted:
                    from unittest.mock import patch

                    from workshop_ml.secure_round import release_receipt

                    checkpoint = root / "alpha/released.safetensors"
                    context = {
                        "study": "test-study",
                        "policy": "v1",
                        "profile": "unet-resnet18",
                        "poisoning_profile": "v3",
                    }
                    with patch.dict(os.environ, env):
                        receipt = release_receipt(context, checkpoint, root / "release-audit")
                        self.assertEqual(receipt["decision"], "approved")
                        self.assertEqual(receipt["poisoning_profile"], "v3")
                        self.assertEqual(set(receipt["sites"]), set(hospitals))
                        self.assertTrue(
                            all(s["poisoning_profile"] == "v3" for s in receipt["sites"].values())
                        )
                        with self.assertRaisesRegex(ValueError, "differs from enrolled study"):
                            release_receipt(
                                {**context, "poisoning_profile": "v2"},
                                checkpoint,
                                root / "wrong-profile",
                            )
                        self.assertEqual(receipt["samples"], 3)
                        self.assertEqual(
                            checkpoint.read_bytes(),
                            (root / "gamma/released.safetensors").read_bytes(),
                        )
                        with self.assertRaisesRegex(ValueError, "differs"):
                            release_receipt(
                                context, root / "baseline.safetensors", root / "wrong-model"
                            )
                    self.assertEqual(len(list((root / "public").glob("*/alpha.release.json"))), 2)
                    for session in (root / "public").iterdir():
                        self.assertFalse(any(session.glob("*.partial.json")))
                        for hospital in hospitals:
                            message = json.loads(
                                (session / f"{hospital}.update.json").read_bytes()
                            )["message"]["payload"]
                            self.assertTrue((session / "blobs" / message["cipher"]).is_file())
                            self.assertFalse((session / "blobs" / message["candidate"]).exists())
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
