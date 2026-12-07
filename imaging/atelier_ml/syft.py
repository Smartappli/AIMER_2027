"""Run the same imaging study over the encrypted syft-flwr file transport."""

import os
import re
from uuid import uuid4

import flwr as fl
from flwr.common import ArrayRecord, ConfigRecord, Context, Message, MetricRecord, RecordDict
from flwr.serverapp.strategy.strategy_utils import aggregate_arrayrecords

from .training import network


def context():
    return Context(
        run_id=uuid4().int >> 64, node_id=0, node_config={}, state=RecordDict(), run_config={}
    )


def configuration():
    name = os.environ["FLOWER_STUDY"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", name):
        raise ValueError("Invalid study name")
    sites = [s.strip() for s in os.environ["SYFT_DATASITES"].split(",")]
    aggregator = os.environ["SYFT_AGGREGATOR"]
    if (
        len(set(sites)) != len(sites)
        or len(sites) < 2
        or aggregator in sites
        or any(not re.fullmatch(r"[^@\s,]+@[^@\s,]+\.[^@\s,]+", s) for s in [*sites, aggregator])
    ):
        raise ValueError("Configure distinct Syft identities for the aggregator and hospitals")
    if os.environ.get("SYFT_FLWR_ENCRYPTION_ENABLED", "true").lower() != "true":
        raise ValueError("Encrypted SyftBox messages are required for imaging studies")
    return name, sites, aggregator


def site_app(site):
    app = fl.client.ClientApp()

    @app.train()
    def fit(message, ctx):
        record = message.content
        arrays, n, _ = site.fit(record["arrays"].to_numpy_ndarrays(), record["config"])
        return Message(
            RecordDict(
                {"arrays": ArrayRecord(arrays), "metrics": MetricRecord({"num-examples": n})}
            ),
            reply_to=message,
        )

    @app.evaluate()
    def evaluate(message, ctx):
        record = message.content
        loss, n, _ = site.evaluate(record["arrays"].to_numpy_ndarrays(), record["config"])
        return Message(
            RecordDict({"metrics": MetricRecord({"loss": float(loss), "num-examples": n})}),
            reply_to=message,
        )

    return app


def exchange(grid, nodes, kind, arrays, config):
    messages = [
        grid.create_message(
            content=RecordDict({"arrays": arrays, "config": ConfigRecord(config)}),
            message_type=kind,
            dst_node_id=node,
            group_id=str(config["round"]),
        )
        for node in nodes
    ]
    replies = list(
        grid.send_and_receive(messages, timeout=float(os.environ.get("SYFT_TIMEOUT", "600")))
    )
    if (
        {r.metadata.src_node_id for r in replies} != set(nodes)
        or len(replies) != len(nodes)
        or any(r.has_error() for r in replies)
    ):
        raise RuntimeError("The study did not receive a valid reply from every hospital")
    return [r.content for r in replies]


def run_rounds(grid, study, expected, rounds, model):
    nodes = list(grid.get_node_ids())
    if len(nodes) != expected or rounds < 1:
        raise ValueError("Unexpected participant count or round count")
    arrays = ArrayRecord([p.detach().cpu().numpy() for p in model.parameters()])
    for round_id in range(1, rounds + 1):
        config = {"study": study, "round": round_id, "rounds": rounds}
        records = exchange(grid, nodes, "train", arrays, config)
        arrays = aggregate_arrayrecords(records, "num-examples")
        exchange(grid, nodes, "evaluate", arrays, config)
    return arrays


def run_site(site):
    from syft_flwr.client import create_client
    from syft_flwr.fl_orchestrator import syftbox_flwr_client

    study, sites, _ = configuration()
    identity = create_client(transport="syftbox").email
    if identity not in sites or site.study != study:
        raise ValueError("Hospital identity or study mismatch")
    syftbox_flwr_client(site_app(site), context(), app_name=study)
    if not site.finished:
        raise RuntimeError("Final aggregate missing")


def run_server():
    from syft_flwr.client import create_client
    from syft_flwr.fl_orchestrator import syftbox_flwr_server

    study, sites, aggregator = configuration()
    if create_client(transport="syftbox").email != aggregator:
        raise ValueError("Aggregator identity mismatch")
    app = fl.server.ServerApp()
    completed = []

    @app.main()
    def main(grid, ctx):
        run_rounds(grid, study, len(sites), int(os.environ.get("FLOWER_ROUNDS", "1")), network())
        completed.append(True)

    syftbox_flwr_server(app, context(), datasites=sites, app_name=study)
    if not completed:
        raise RuntimeError("Incomplete Syft federation")
