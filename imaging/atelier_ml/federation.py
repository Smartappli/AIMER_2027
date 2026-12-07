"""Flower FedAvg over model parameters. Images, labels and normalization buffers stay at each site."""

import json
import os
from pathlib import Path

import flwr as fl
import grpc
import numpy as np
import torch
from torch.utils.data import DataLoader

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
    def __init__(self, model, data, study, epochs, progress, tracking=None):
        self.model, self.data, self.study, self.epochs = model, data, study, epochs
        self.progress = progress
        self.tracking = tracking
        self.finished = False

    def get_parameters(self, config):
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
        self.receive(parameters, config)
        round_id, rounds = config["round"], config["rounds"]

        def progress(done, total):
            self.progress((round_id - 1) * (total + 1) + done, rounds * (total + 1))

        train(
            self.model,
            self.data,
            self.epochs,
            progress,
            tracking=self.tracking,
            first_epoch=(round_id - 1) * self.epochs,
        )
        return self.get_parameters({}), len(self.data), {}

    def evaluate(self, parameters, config):
        self.receive(parameters, config)
        self.model.eval()
        loss = 0.0
        with torch.no_grad():
            for images, masks in DataLoader(self.data, batch_size=2):
                loss += torch.nn.functional.binary_cross_entropy_with_logits(
                    self.model(images), masks
                ).item() * len(images)
        steps = self.epochs * ((len(self.data) + 1) // 2) + 1
        self.progress(config["round"] * steps, config["rounds"] * steps)
        self.finished = config["round"] == config["rounds"]
        if self.tracking:
            self.tracking.metric("federated_local_bce", loss / len(self.data), config["round"])
        return loss / len(self.data), len(self.data), {}


def launch_site(site):
    ca = os.environ.get("FLOWER_CA")
    insecure = os.environ.get("FLOWER_DEMO_INSECURE") == "1"
    if not ca and not insecure:
        raise ValueError("Configure FLOWER_CA for the federation")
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
    def aggregate_fit(self, server_round, results, failures):
        if failures or len(results) < self.min_fit_clients:
            raise RuntimeError("The study requires updates from every participating hospital")
        return super().aggregate_fit(server_round, results, failures)


def coordinate():
    sites = int(os.environ.get("FLOWER_SITES", "2"))
    rounds = int(os.environ.get("FLOWER_ROUNDS", "1"))
    study = os.environ["FLOWER_STUDY"]
    if sites < 2 or rounds < 1:
        raise ValueError("At least two sites and one round are required")
    model = network()
    weights = fl.common.ndarrays_to_parameters([v.detach().numpy() for v in model.parameters()])

    def config(number):
        return {"round": number, "rounds": rounds, "study": study}

    avg = StudyAverage(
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
    if os.environ.get("FLOWER_DEMO_INSECURE") != "1":
        tls = tuple(
            Path(os.environ[k]).read_bytes() for k in ("FLOWER_CA", "FLOWER_CERT", "FLOWER_KEY")
        )
    fl.server.start_server(
        server_address=os.environ.get("FLOWER_LISTEN", "0.0.0.0:8080"),
        config=fl.server.ServerConfig(num_rounds=rounds, round_timeout=600),
        strategy=avg,
        certificates=tls,
    )


if __name__ == "__main__":
    coordinate()
