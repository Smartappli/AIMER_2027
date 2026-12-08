"""Persist quarantine decisions before attempting delivery to MLflow."""

import hashlib
import json
import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

LOG = logging.getLogger(__name__)


def connect():
    db = sqlite3.connect(Path(os.environ["QUALITY_AUDIT_DB"]), timeout=15)
    db.execute(
        "CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, payload TEXT NOT NULL, delivered INTEGER NOT NULL DEFAULT 0)"
    )
    return db


def record(context, report):
    identity = {k: context[k] for k in ("study", "id", "attempt", "round")}
    event_id = hashlib.sha256(
        json.dumps([identity, report["digest"]], sort_keys=True).encode()
    ).hexdigest()
    payload = json.dumps({**identity, "report": report}, allow_nan=False)
    with closing(connect()) as db, db:
        db.execute("INSERT OR IGNORE INTO alerts(id,payload) VALUES (?,?)", (event_id, payload))
    return event_id


def deliver(client, event_id, payload):
    from mlflow.exceptions import MlflowException

    name = "aimer/model-quality"
    experiment = client.get_experiment_by_name(name)
    if experiment is None:
        try:
            exp_id = client.create_experiment(name)
        except MlflowException as exc:
            if exc.error_code != "RESOURCE_ALREADY_EXISTS":
                raise
            exp_id = client.get_experiment_by_name(name).experiment_id
    else:
        exp_id = experiment.experiment_id
    report = payload["report"]
    tags = {
        "aimer.alert_id": event_id,
        "aimer.decision": report["decision"],
        "aimer.checkpoint": report["digest"],
        "aimer.policy": report["policy"],
        "aimer.reference": report["baseline"],
        "aimer.study": str(payload["study"]),
        "aimer.job_id": str(payload["id"]),
        "aimer.attempt": str(payload["attempt"]),
        "aimer.round": str(payload["round"]),
    }
    existing = client.search_runs(
        [exp_id], filter_string=f"tags.`aimer.alert_id` = '{event_id}'", max_results=1
    )
    run = existing[0] if existing else client.create_run(exp_id, tags=tags)
    run_id = run.info.run_id

    def log(site, info, prefix):
        key = f"{prefix}.{site}"
        client.set_tag(run_id, key + ".reasons", ",".join(info["reasons"]) or "passed")
        for field in ("policy_digest", "data_version"):
            if field in info:
                client.set_tag(run_id, key + "." + field, info[field])
        for metric, value in info["metrics"].items():
            client.log_metric(run_id, key + "." + metric, value)

    for site, info in report["sites"].items():
        log(site, info, "site")
    for excluded, diagnostics in report.get("leave_one_out", {}).items():
        for site, info in diagnostics.items():
            log(site, info, "without." + excluded)
    client.set_terminated(run_id, "FINISHED")


def flush():
    uri = os.environ.get("MLFLOW_TRACKING_URI")
    if not uri:
        return
    from mlflow import MlflowClient

    try:
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT id,payload FROM alerts WHERE delivered=0 ORDER BY rowid LIMIT 1"
            ).fetchone()
            if row:
                deliver(MlflowClient(tracking_uri=uri), row[0], json.loads(row[1]))
                db.execute("UPDATE alerts SET delivered=1 WHERE id=?", (row[0],))
    except Exception as exc:
        LOG.warning("Model quality audit delivery pending (%s)", type(exc).__name__)
