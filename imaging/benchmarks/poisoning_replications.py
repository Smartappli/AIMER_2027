"""Compare release policies on the same sequence of synthetic three-hospital panels."""

import argparse
import hashlib
import json
import os
import time
from itertools import combinations
from pathlib import Path

from mlflow.entities import Metric

from workshop_ml.tracking import start_run

from . import poisoning
from .reporting import write

POLICIES = {
    "v1": poisoning.COHORT / "policy.json",
    "v2": poisoning.COHORT / "policy-corroborated.json",
    "v3": poisoning.COHORT / "policy-concordance.json",
}


def accumulate_rates(pooled, record):
    flat = poisoning.metrics(record["quality"])
    for key in flat:
        if key.endswith(".total"):
            group = key.removesuffix(".total")
            counts = pooled.setdefault(group, {"events": 0, "total": 0})
            counts["events"] += flat[group + ".events"]
            counts["total"] += flat[key]


def evaluate(first_seed, replications, policies):
    if first_seed < 0 or replications < 1:
        raise ValueError("Choose a non-negative first seed and at least one replication")
    pooled = {name: {} for name in policies}
    pairs = list(combinations(policies, 2))
    changes = {f"{new}_vs_{old}": {} for old, new in pairs}
    panels = []
    profiles = {}
    for seed in range(first_seed, first_seed + replications):
        records = {
            name: poisoning.measure(policy_path=path, replication_seed=seed)
            for name, path in policies.items()
        }
        for name, record in records.items():
            proto = record["protocol"]
            profile = {"revision": proto["revision"], "sha256": proto["policy.json"]}
            if profiles.setdefault(name, profile) != profile:
                raise ValueError(f"{name} policy changed during evaluation")
            accumulate_rates(pooled[name], record)
        reference = records[next(iter(policies))]
        protocol = reference["protocol"]
        panels.append(
            {
                "seed": seed,
                "observations_sha256": protocol["observations.csv"],
                "adjudication_sha256": protocol["adjudication.csv"],
            }
        )
        for old, new in pairs:
            results = poisoning.comparison(records[new], records[old])["rates"]
            for group, rates in results.items():
                counts = changes[f"{new}_vs_{old}"].setdefault(
                    group, {"higher_rate_panels": 0, "lower_rate_panels": 0}
                )
                counts["higher_rate_panels"] += int(rates["after"] > rates["before"])
                counts["lower_rate_panels"] += int(rates["after"] < rates["before"])
                for key in ("new_alerts", "cleared_alerts"):
                    if key in rates:
                        counts[key] = counts.get(key, 0) + rates[key]

    for groups in pooled.values():
        for counts in groups.values():
            if counts["total"]:
                counts["rate"] = counts["events"] / counts["total"]
    for old, new in pairs:
        for group, counts in changes[f"{new}_vs_{old}"].items():
            counts["delta_pp"] = 100 * (pooled[new][group]["rate"] - pooled[old][group]["rate"])
    return {
        "commit": reference["commit"],
        "scope": "synthetic",
        "scoring_revision": protocol["scoring_revision"],
        "versions": reference["versions"],
        "profiles": profiles,
        "panels": panels,
        "pooled": pooled,
        "paired": changes,
    }


def track(report, uri):
    panels = report["panels"]
    parameters = {
        "first_seed": panels[0]["seed"],
        "replications": len(panels),
        "hospitals": len(poisoning.SITES),
        "scoring_revision": report["scoring_revision"],
        "panels_sha256": hashlib.sha256(json.dumps(panels, sort_keys=True).encode()).hexdigest(),
    }
    for name, profile in report["profiles"].items():
        parameters.update({f"{name}.{key}": value for key, value in profile.items()})
    run = start_run(
        uri,
        poisoning.EXPERIMENT + "-replications",
        parameters,
        {
            "git.commit": report["commit"],
            "aimer.scope": "synthetic",
            "mlflow.runName": f"Paired policies · seeds {panels[0]['seed']}–{panels[-1]['seed']}",
        },
    )
    try:
        timestamp = time.time_ns() // 1_000_000
        for section in ("pooled", "paired"):
            for name, groups in report[section].items():
                metrics = [
                    Metric(f"{name}.{group}.{key}", float(value), timestamp, 0)
                    for group, measures in groups.items()
                    for key, value in measures.items()
                ]
                run.client.log_batch(run.id, metrics=metrics, synchronous=True)
        run.client.set_terminated(run.id, "FINISHED")
    except Exception:
        run.finish("FAILED")
        raise
    return run.id


def summary(report):
    panels = report["panels"]
    names = list(report["pooled"])
    lines = [
        "### Paired synthetic three-hospital replications",
        "",
        f"{len(panels)} panels, seeds {panels[0]['seed']} through {panels[-1]['seed']}. "
        "Each rate is the total number of alerts divided by the total eligible rounds. "
        "Subgroups overlap. Clinical performance requires independent hospital data.",
        "",
        "| Outcome | " + " | ".join(names) + " |",
        "| --- | " + " | ".join("---:" for _ in names) + " |",
    ]
    for group in report["pooled"][names[0]]:
        row = []
        for name in names:
            counts = report["pooled"][name][group]
            row.append(
                f"{counts['events']}/{counts['total']} ({counts['rate']:.1%})"
                if counts["total"]
                else "n/a"
            )
        lines.append(f"| {group} | " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first-seed", type=int, default=937100)
    parser.add_argument("--replications", type=int, default=20)
    parser.add_argument("--output", type=Path, default=Path("reports/poisoning-replications"))
    parser.add_argument("--tracking-uri", default=os.environ.get("MLFLOW_TRACKING_URI"))
    args = parser.parse_args(argv)
    report = evaluate(args.first_seed, args.replications, POLICIES)
    args.output.mkdir(parents=True, exist_ok=True)
    uri = args.tracking_uri or "sqlite:///" + (args.output / "mlflow.db").resolve().as_posix()
    report["mlflow_run_id"] = track(report, uri)
    write(args.output / "run.json", report)
    message = summary(report)
    (args.output / "summary.md").write_text(message, encoding="utf-8")
    print(message, f"MLflow run {report['mlflow_run_id']}")


if __name__ == "__main__":
    main()
