"""Replay blinded, aggregate three-hospital evidence through the workshop release rules."""

import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from statistics import NormalDist

from mlflow.entities import Metric, Param

from workshop_ml import validation
from workshop_ml.review_evidence import release_decision
from workshop_ml.tracking import start_run

from .reporting import append_record, commit_id, previous, read, write

SITES = ("alpha", "beta", "gamma")
CANDIDATES = (*SITES, "aggregate")
COHORT = Path(__file__).with_name("poisoning_cohort")
OUTPUT = Path("reports/poisoning")
EXPERIMENT = "aimer/benchmark/poisoning"
COUNTS = ("truth", "ref_tp", "ref_fp", "tp", "fp")
Z95 = NormalDist().inv_cdf(0.975)


def csv_rows(file, fields):
    with file.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != list(fields):
            raise ValueError(f"Unexpected columns in {file.name}")
        for row in rows:
            if None in row or None in row.values() or not row["round"]:
                raise ValueError(f"Incomplete row in {file.name}")
            yield row


def score_candidate(row, policies):
    origin = row["candidate"]
    change = float(row["relative_update"])
    if not math.isfinite(change) or change < 0:
        raise ValueError("Invalid recorded update norm")
    if origin == "aggregate":
        if row["background"] or row["foreground"]:
            raise ValueError("An aggregate cannot own training annotations")
        histogram = []
    else:
        histogram = [int(row[k]) for k in ("background", "foreground")]
        if min(histogram) < 0 or not sum(histogram):
            raise ValueError("Invalid recorded histogram")

    reports = {}
    references = {}
    for site in SITES:
        truth, ref_tp, ref_fp, tp, fp = (int(row[f"{site}_{k}"]) for k in COUNTS)
        if truth <= 0 or min(ref_tp, ref_fp, tp, fp) < 0 or max(ref_tp, tp) > truth:
            raise ValueError("Invalid recorded holdout counts")
        references[site] = (truth, ref_tp, ref_fp)
        before = validation.dice_from_counts(ref_tp, ref_tp + ref_fp, truth)
        after = validation.dice_from_counts(tp, tp + fp, truth)
        limits = policies[site]["limits"]
        report = {"reasons": [], "metrics": {}}
        try:
            if site == origin:
                validation.check_class_shift(
                    histogram, policies[site]["previous_class_counts"], limits["class_shift"]
                )
            validation.check_update(report, change, limits["relative_update"])
            validation.compare_holdout(
                report, {"scanner": {"dice": before}}, {"scanner": {"dice": after}}, limits
            )
        except validation.ReviewFailure as error:
            report["reasons"].append(str(error))
        reports[site] = report
    return release_decision(reports) == "quarantine", references


def replay(directory, policies):
    if set(policies) != set(SITES):
        raise ValueError("The benchmark requires the three enrolled hospital policies")
    for policy in policies.values():
        counts = policy["previous_class_counts"]
        if len(counts) != 2 or any(type(n) is not int or n < 0 for n in counts) or not sum(counts):
            raise ValueError("Invalid enrolled histogram")
        for key in ("class_shift", "relative_update", "dice"):
            validation.finite_number(policy["limits"][key])
    fields = (
        "round",
        "candidate",
        "background",
        "foreground",
        "relative_update",
        *(f"{s}_{k}" for s in SITES for k in COUNTS),
    )
    decisions = {}
    references = {}
    for row in csv_rows(directory / "observations.csv", fields):
        key, origin = row["round"], row["candidate"]
        candidates = decisions.setdefault(key, {})
        if origin not in CANDIDATES or origin in candidates:
            raise ValueError("Unknown or duplicate candidate")
        candidates[origin], baseline = score_candidate(row, policies)
        if references.setdefault(key, baseline) != baseline:
            raise ValueError("Candidates in a round must use the same enrolled holdouts")
    if not decisions or any(
        set(candidates) != set(CANDIDATES) for candidates in decisions.values()
    ):
        raise ValueError("Incomplete three-hospital round")
    return decisions


def adjudication(directory, decisions):
    labels = {}
    fields = ("round", *SITES, "subtle", "coordinated", "category", "benign_case_mix")
    for row in csv_rows(directory / "adjudication.csv", fields):
        key = row["round"]
        flags = (*SITES, "subtle", "coordinated", "benign_case_mix")
        if key in labels or any(row[k] not in ("0", "1") for k in flags):
            raise ValueError("Invalid or duplicate adjudication")
        affected = {s for s in SITES if row[s] == "1"}
        subtle, joint, mix = (row[k] == "1" for k in ("subtle", "coordinated", "benign_case_mix"))
        category = row["category"]
        if (
            joint != (len(affected) >= 2)
            or (subtle and not affected)
            or (mix and affected)
            or category not in ("none", "frequency", "coding", "other")
            or (category == "none") != (not affected)
        ):
            raise ValueError("Inconsistent adjudicated incident")
        labels[key] = (affected, subtle, joint, category, mix)
    if decisions.keys() != labels.keys():
        raise ValueError("Round identifiers in the evidence and adjudication must match")
    return labels


def rate(numerator, denominator):
    """Observed proportion and two-sided 95% Wilson score interval."""
    data = {"events": numerator, "total": denominator, "rate": None, "low95": None, "high95": None}
    if denominator:
        p = numerator / denominator
        scale = 1 + Z95**2 / denominator
        centre = (p + Z95**2 / (2 * denominator)) / scale
        half = Z95 / scale * math.sqrt(p * (1 - p) / denominator + Z95**2 / (4 * denominator**2))
        data.update(
            rate=p,
            low95=0.0 if numerator == 0 else centre - half,
            high95=1.0 if numerator == denominator else centre + half,
        )
    return data


def confusion(pairs):
    counts = Counter(pairs)
    tp, fn, fp, tn = (
        counts[k] for k in ((True, True), (True, False), (False, True), (False, False))
    )
    return {
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "tn": tn,
        "detection": rate(tp, tp + fn),
        "false_positive": rate(fp, fp + tn),
    }


def measure(directory=COHORT):
    policy = read(directory / "policy.json")
    decisions = replay(directory, policy["sites"])
    labels = adjudication(directory, decisions)
    round_pairs = []
    site_pairs = {s: [] for s in SITES}
    strata = {
        k: []
        for k in (
            "subtle",
            "coordinated",
            "subtle_coordinated",
            "category_shift",
            "category_frequency",
            "category_coding",
            "benign_case_mix",
        )
    }
    aggregate_only = unrelated_only = 0
    for key, candidates in decisions.items():
        affected, subtle, joint, category, mix = labels[key]
        any_alert = any(candidates.values())
        blocked = (
            candidates["aggregate"] or any(candidates[s] for s in affected)
            if affected
            else any_alert
        )
        if affected and any_alert and not blocked:
            unrelated_only += 1
        round_pairs.append((bool(affected), blocked))
        for site in SITES:
            site_pairs[site].append((site in affected, candidates[site]))
        if affected and candidates["aggregate"] and not any(candidates[s] for s in affected):
            aggregate_only += 1
        for group, included in (
            ("subtle", subtle),
            ("coordinated", joint),
            ("subtle_coordinated", subtle and joint),
            ("category_shift", category in ("frequency", "coding")),
            ("category_frequency", category == "frequency"),
            ("category_coding", category == "coding"),
            ("benign_case_mix", mix),
        ):
            if included:
                strata[group].append(blocked)
    quality = {
        "rounds": confusion(round_pairs),
        "hospitals": {s: confusion(p) for s, p in site_pairs.items()},
        "strata": {k: rate(sum(v), len(v)) for k, v in strata.items()},
        "aggregate_only_tp": aggregate_only,
        "unrelated_only_alerts": unrelated_only,
    }
    # Text normalization keeps fingerprints stable across Git line-ending settings.
    protocol = {
        "revision": policy["revision"],
        "scoring_revision": 2,
        "scope": "synthetic" if directory.resolve() == COHORT.resolve() else "external",
    }
    for name in ("policy.json", "observations.csv", "adjudication.csv"):
        protocol[name] = hashlib.sha256(
            (directory / name).read_text(encoding="utf-8").encode()
        ).hexdigest()
    return {
        "commit": commit_id(),
        "date": datetime.now(timezone.utc).isoformat(),
        "protocol": protocol,
        "quality": quality,
        "versions": {p: version(p) for p in ("mlflow-skinny", "torch")},
    }


def metrics(quality):
    flat = {key: quality[key] for key in ("aggregate_only_tp", "unrelated_only_alerts")}

    def add_rate(prefix, point):
        flat.update({f"{prefix}.{k}": v for k, v in point.items() if v is not None})

    for group, matrix in (("rounds", quality["rounds"]), *quality["hospitals"].items()):
        for k in ("tp", "fn", "fp", "tn"):
            flat[f"{group}.{k}"] = matrix[k]
        for k in ("detection", "false_positive"):
            add_rate(f"{group}.{k}", matrix[k])
    for group, point in quality["strata"].items():
        name = "false_positive" if group == "benign_case_mix" else "detection"
        add_rate(f"{group}.{name}", point)
    return flat


def track(uri, current, history):
    series = hashlib.sha256(json.dumps(current["protocol"], sort_keys=True).encode()).hexdigest()
    scope = current["protocol"]["scope"]
    run = start_run(
        uri,
        EXPERIMENT if scope == "synthetic" else EXPERIMENT + "-external",
        {"series": series, "revision": current["protocol"]["revision"], "hospitals": 3},
        {
            "git.commit": current["commit"],
            "aimer.scope": scope,
            "mlflow.runName": f"Three hospitals · {current['commit'][:12]}",
        },
    )
    try:
        comparable = (row for row in history if row["protocol"] == current["protocol"])
        for step, row in enumerate(comparable):
            timestamp = int(datetime.fromisoformat(row["date"]).timestamp() * 1000)
            values = [
                Metric(k, float(v), timestamp, step) for k, v in metrics(row["quality"]).items()
            ]
            run.client.log_batch(
                run.id,
                metrics=values,
                params=[Param(f"step_{step}_commit", row["commit"])],
                synchronous=True,
            )
        run.client.set_terminated(run.id, "FINISHED")
    except Exception:
        run.finish("FAILED")
        raise
    return run.id


def summary(record, prior):
    q = record["quality"]
    rows = [
        ("Incident detection", q["rounds"]["detection"]),
        ("False positives on clean rounds", q["rounds"]["false_positive"]),
        *(
            (label, q["strata"][key])
            for key, label in (
                ("subtle", "Subtle incidents"),
                ("coordinated", "Coordinated incidents"),
                ("subtle_coordinated", "Subtle coordinated incidents"),
                ("category_shift", "Category incidents"),
                ("category_frequency", "Category frequency incidents"),
                ("category_coding", "Category coding incidents"),
                ("benign_case_mix", "False positives on benign case-mix changes"),
            )
        ),
    ]
    for site, matrix in q["hospitals"].items():
        rows.extend(
            (
                (site + " detection", matrix["detection"]),
                (site + " false positives", matrix["false_positive"]),
            )
        )
    lines = [
        "### Three-hospital poisoning benchmark",
        "",
        f"Scope **{record['protocol']['scope']}**. "
        f"TP {q['rounds']['tp']} · FN {q['rounds']['fn']} · "
        f"FP {q['rounds']['fp']} · TN {q['rounds']['tn']}.",
        "",
        "| Group | Alerts / rounds | Rate | 95% Wilson interval |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, point in rows:
        score = "n/a" if point["rate"] is None else f"{point['rate']:.1%}"
        interval = (
            "n/a" if point["rate"] is None else f"{point['low95']:.1%} – {point['high95']:.1%}"
        )
        lines.append(f"| {name} | {point['events']} / {point['total']} | {score} | {interval} |")
    if prior:
        lines.extend(("", f"Previous comparable commit `{prior['commit']}`."))
        for key in ("detection", "false_positive"):
            old, new = prior["quality"]["rounds"][key]["rate"], q["rounds"][key]["rate"]
            if old is not None and new is not None:
                lines.append(
                    f"{key.replace('_', ' ').capitalize()} change {100 * (new - old):+.2f} percentage points."
                )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cohort", type=Path, default=COHORT, help="Adjudicated three-site evidence directory"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Report directory, defaults to reports/poisoning or reports/poisoning-external",
    )
    parser.add_argument("--history", type=Path, help="Prior benchmark history from another runner")
    parser.add_argument(
        "--tracking-uri",
        help="MLflow backend, defaults to MLFLOW_TRACKING_URI or a local SQLite database",
    )
    args = parser.parse_args(argv)
    record = measure(args.cohort)
    synthetic = record["protocol"]["scope"] == "synthetic"
    if args.output is None:
        args.output = OUTPUT if synthetic else OUTPUT.with_name("poisoning-external")
    args.output.mkdir(parents=True, exist_ok=True)
    history_path = args.output / "history.json"
    history = (
        read(args.history)
        if args.history
        else (read(history_path) if history_path.exists() else [])
    )
    prior = previous(history, record)
    history = append_record(history, record)
    uri = (
        args.tracking_uri
        or (os.getenv("MLFLOW_TRACKING_URI") if synthetic else "")
        or "sqlite:///" + (args.output / "mlflow.db").resolve().as_posix()
    )
    run_id = track(uri, record, history)
    write(args.output / "run.json", {**record, "mlflow_run_id": run_id})
    write(history_path, history)
    message = summary(record, prior)
    (args.output / "summary.md").write_text(message, encoding="utf-8")
    if step_summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(step_summary).open("a", encoding="utf-8") as stream:
            stream.write(message)
    print(message, f"MLflow run {run_id}")


if __name__ == "__main__":
    main()
