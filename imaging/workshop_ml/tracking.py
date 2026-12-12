"""MLflow tracking for a worker attempt or an aggregate counting benchmark."""

import logging
import os
import time
from contextlib import contextmanager
from importlib.metadata import version

from .review_evidence import training_fields

LOG = logging.getLogger(__name__)


class TrackingRun:
    def __init__(self, client, run_id):
        self.client = client
        self.id = run_id

    def metric(self, name, value, step=0):
        try:
            self.client.log_metric(self.id, name, float(value), step=step)
        except Exception as exc:
            LOG.warning("MLflow metric unavailable (%s)", type(exc).__name__)

    def resource_sample(self, values):
        from mlflow.entities import Metric

        timestamp = time.time_ns() // 1_000_000
        step = int(values.get("wall_seconds", 0))
        try:
            self.client.log_batch(
                self.id,
                metrics=[
                    Metric(key, float(value), timestamp, step) for key, value in values.items()
                ],
            )
        except Exception as exc:
            LOG.warning("MLflow resource sample unavailable (%s)", type(exc).__name__)

    def finish(self, status):
        try:
            self.client.set_terminated(self.id, status)
        except Exception as exc:
            LOG.warning("MLflow run status unavailable (%s)", type(exc).__name__)


def start_run(uri, experiment, params, tags):
    from mlflow import MlflowClient
    from mlflow.entities import Param
    from mlflow.exceptions import MlflowException

    client = MlflowClient(tracking_uri=uri)
    existing = client.get_experiment_by_name(experiment)
    if existing is None:
        try:
            exp_id = client.create_experiment(experiment)
        except MlflowException as exc:
            if exc.error_code != "RESOURCE_ALREADY_EXISTS":
                raise
            exp_id = client.get_experiment_by_name(experiment).experiment_id
    else:
        exp_id = existing.experiment_id
    run = TrackingRun(client, client.create_run(exp_id, tags=tags).info.run_id)
    try:
        client.log_batch(
            run.id,
            params=[Param(k, str(v)) for k, v in {**params, "pytorch": version("torch")}.items()],
        )
    except Exception:
        run.finish("FAILED")
        raise
    return run


@contextmanager
def experiment(name, params, tags, resources=None):
    run = None
    uri = os.environ.get("MLFLOW_TRACKING_URI")
    if name and uri:
        try:
            run = start_run(uri, name, params, tags)
        except Exception as exc:
            LOG.warning("MLflow tracking unavailable (%s)", type(exc).__name__)
    started = time.monotonic()
    status = "FAILED"
    try:
        yield run
        status = "FINISHED"
    finally:
        if run is not None:
            run.metric("duration_seconds", time.monotonic() - started)
            if resources is not None:
                run.resource_sample(resources.snapshot())
            run.finish(status)


def worker_experiment(job, resources=None):
    tenant = job.get("tenant_id")
    name = f"aimer/tenant-{tenant}" if type(tenant) is int and tenant > 0 else None
    params = {"task": job["task"], "device": job.get("device", "cpu")}
    aggregate = bool(job.get("contributions"))
    params["operation"] = "aggregation" if aggregate else job["task"]
    for field in training_fields(job["task"], aggregate=aggregate):
        if field in job:
            params[field] = job[field]
    return experiment(
        name,
        params,
        {"aimer.job_id": job["id"], "aimer.attempt": str(job.get("attempt", 1))},
        resources,
    )
