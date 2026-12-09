"""Flower FedAvg over model parameters. Images, labels and normalization buffers stay at each site."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import flwr as fl
import grpc
import numpy as np
import torch
from torch.utils.data import DataLoader

from .quality_data import segmentation_inventory
from .round_review import RoundReview, signature
from .training import Patches, network, train


def dataset_at_site(directory, study=None):
    root = Path(directory).resolve(strict=True)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if study is not None and manifest.get("study") != study:
        raise ValueError("Local dataset belongs to another federation")
    cases = []
    for item in manifest["cases"]:
        entry = {}
        for role in ("image", "mask"):
            path = (root / item[role]).resolve(strict=True)
            if not path.is_relative_to(root):
                raise ValueError("Invalid local dataset path")
            entry[role] = path
        cases.append(entry)
    return Patches(cases)


class Site(fl.client.NumPyClient):
    def __init__(self, model, data, study, epochs, progress, tracking=None, *, device="cpu"):
        self.model, self.data, self.study, self.epochs = model, data, study, epochs
        self.progress = progress
        self.tracking = tracking
        self.device = device
        self.finished = False
        self.secure = None
        if os.environ.get("FHE_ROSTER"):
            from .secure_round import SecureClient

            self.secure = SecureClient(study)

    def get_parameters(self, config):
        if self.secure:
            # A Flower GetParameters RPC must never disclose in-progress local training.
            from safetensors.torch import load_file

            approved = load_file(str(self.secure.parent))
            return [approved[name].numpy().copy() for name, _ in self.model.named_parameters()]
        return [v.detach().cpu().numpy().copy() for v in self.model.parameters()]

    def receive(self, parameters, config):
        if config["study"] != self.study:
            raise ValueError("Federation mismatch")
        with torch.no_grad():
            for value, incoming in zip(self.model.parameters(), parameters, strict=True):
                if value.shape != incoming.shape or not np.isfinite(incoming).all():
                    raise ValueError("Invalid federated model update")
                value.copy_(torch.from_numpy(incoming))

    def fit(self, parameters, config):
        if self.secure:
            self.secure.receive(self.model, parameters, config)
        else:
            self.receive(parameters, config)
        round_id, rounds = config["round"], config["rounds"]

        def progress(done, total):
            self.progress((round_id - 1) * (total + 1) + done, rounds * (total + 1))

        train(
            self.model,
            self.data,
            self.epochs,
            progress,
            device=self.device,
            tracking=self.tracking,
            first_epoch=(round_id - 1) * self.epochs,
        )
        inventory = segmentation_inventory(self.data)
        if self.secure:
            return self.secure.submit(self.model, inventory, round_id)
        arrays = self.get_parameters({})
        site = os.environ["HOSPITAL_HOST"].split(".")[0]
        signed = signature(
            os.environ["HOSPITAL_TOKEN"], config["challenge"], site, inventory, arrays
        )
        return (
            arrays,
            len(self.data),
            {"site": site, "inventory": json.dumps(inventory), "signature": signed},
        )

    def evaluate(self, parameters, config):
        if self.secure:
            self.secure.receive(self.model, parameters, config, evaluate_result=True)
        else:
            self.receive(parameters, config)
        self.model.to(self.device).eval()
        loss = 0.0
        with torch.no_grad():
            for images, masks in DataLoader(self.data, batch_size=2):
                loss += torch.nn.functional.binary_cross_entropy_with_logits(
                    self.model(images.to(self.device)), masks.to(self.device)
                ).item() * len(images)
        self.model.cpu()
        steps = self.epochs * ((len(self.data) + 1) // 2) + 1
        self.progress(config["round"] * steps, config["rounds"] * steps)
        self.finished = config["round"] == config["rounds"]
        if self.tracking:
            self.tracking.metric("federated_local_bce", loss / len(self.data), config["round"])
        if self.secure:
            # Flower requires a numeric loss. No site-level loss leaves this client.
            return 0.0, 0, {}
        return loss / len(self.data), len(self.data), {}


def demo_enabled():
    return os.environ.get("FLOWER_DEMO_INSECURE") == "1" and not os.environ.get("FHE_ROSTER")


def launch_site(site):
    ca = os.environ.get("FLOWER_CA")
    insecure = demo_enabled()
    if not ca and not insecure:
        raise ValueError("Configure FLOWER_CA for the federation")
    if not insecure and not os.environ.get("FHE_ROSTER"):
        raise ValueError("Authenticated hospital federation requires FHE_ROSTER")
    address = os.environ["FLOWER_ADDRESS"]
    roots = Path(ca).read_bytes() if ca else None
    channel = (
        grpc.secure_channel(address, grpc.ssl_channel_credentials(roots))
        if ca
        else grpc.insecure_channel(address)
    )
    # Flower's bidirectional Join stream fails immediately if the coordinator is still starting.
    with channel:
        try:
            grpc.channel_ready_future(channel).result(timeout=120)
        except grpc.FutureTimeoutError as exc:
            raise TimeoutError("Flower coordinator was unreachable for 120 seconds") from exc
    fl.client.start_client(
        server_address=address,
        client=site.to_client(),
        root_certificates=roots,
        insecure=not ca,
    )
    if not site.finished:
        raise RuntimeError("Federation ended before the final aggregate reached this hospital")


class StudyAverage(fl.server.strategy.FedAvg):
    def __init__(self, review, *, encrypted=False, **kwargs):
        super().__init__(**kwargs)
        self.review = review
        self.encrypted = encrypted

    def aggregate_fit(self, server_round, results, failures):
        if failures or len(results) < self.min_fit_clients:
            raise RuntimeError("The study requires updates from every participating hospital")
        return self.review.combine(server_round, results)

    def aggregate_evaluate(self, server_round, results, failures):
        if self.encrypted:
            return None, {}
        return super().aggregate_evaluate(server_round, results, failures)


def coordinate():
    sites = int(os.environ.get("FLOWER_SITES", "3"))
    rounds = int(os.environ.get("FLOWER_ROUNDS", "1"))
    study = os.environ["FLOWER_STUDY"]
    if sites != 3 or rounds < 1:
        raise ValueError("Three enrolled hospitals and at least one round are required")
    with TemporaryDirectory() as tmp:
        serve(study, sites, rounds, tmp)


def serve(study, sites, rounds, folder):
    model = network()
    if os.environ.get("FHE_ROSTER"):
        from .secure_round import SecureCoordinator

        release = SecureCoordinator(model, study, folder)
    elif demo_enabled():
        release = RoundReview(model, study, folder)
    else:
        raise ValueError("Authenticated hospital federation requires FHE_ROSTER")
    weights = fl.common.ndarrays_to_parameters([v.detach().numpy() for v in model.parameters()])

    def config(number):
        return {
            "round": number,
            "rounds": rounds,
            "study": study,
            "challenge": f"{release.run}.{number}",
        }

    avg = StudyAverage(
        release,
        encrypted=bool(os.environ.get("FHE_ROSTER")),
        fraction_fit=1.0,
        fraction_evaluate=1.0,
        min_fit_clients=sites,
        min_evaluate_clients=sites,
        min_available_clients=sites,
        accept_failures=False,
        initial_parameters=weights,
        on_fit_config_fn=config,
        on_evaluate_config_fn=config,
    )
    tls = None
    if not demo_enabled():
        tls = tuple(
            Path(os.environ[k]).read_bytes() for k in ("FLOWER_CA", "FLOWER_CERT", "FLOWER_KEY")
        )
    fl.server.start_server(
        server_address=os.environ.get("FLOWER_LISTEN", "0.0.0.0:8080"),
        config=fl.server.ServerConfig(
            num_rounds=rounds,
            round_timeout=int(os.getenv("FHE_TIMEOUT_SECONDS", "3600"))
            if os.environ.get("FHE_ROSTER")
            else 600,
        ),
        strategy=avg,
        certificates=tls,
    )


if __name__ == "__main__":
    coordinate()
