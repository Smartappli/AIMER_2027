"""Compare paired archive study reports and export one CSV row per measured phase."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

if __package__:
    from .archive_budget import normalize_required_ids
else:
    from archive_budget import normalize_required_ids

STRATEGIES = ("retain", "selective", "budgeted", "full")
REVOKED_GENERATIONS = {
    "baseline": (),
    "revoke_v1": ("v1",),
    "revoke_v2": ("v2",),
    "revoke_v1_v2": ("v1", "v2"),
}
SCENARIOS = tuple(REVOKED_GENERATIONS)
SINGLE_REVOCATIONS = ("revoke_v1", "revoke_v2")
COUNTERS = (
    "get_public_key",
    "decapsulate",
    "sign",
    "version_checks",
    "object_gets",
    "object_puts",
    "bytes_read",
    "bytes_written",
)


def single_loss_frontier(inventory, required_ids=()):
    """Reconstruct the minimum rewrite cost of each guarantee from the verified inventory."""
    required = normalize_required_ids(required_ids)
    if required.difference(record["key"] for record in inventory):
        raise ValueError("A required object is missing from the verified inventory")
    generations = defaultdict(list)
    cost = 0
    for record in inventory:
        if record["key"] in required:
            cost += record["bytes_read"]
        else:
            generations[record["version"]].append(record["bytes_read"])
    highest_loss = max(map(len, generations.values()), default=0)
    marginal_bytes = [0] * highest_loss
    for sizes in generations.values():
        for rank, size in enumerate(sorted(sizes), start=1):
            # Buying the next cheapest member reduces this group's maximum loss by one.
            marginal_bytes[len(sizes) - rank] += size
    frontier = [{"guaranteed_objects": len(inventory) - highest_loss, "minimum_bytes": cost}]
    for losses in reversed(range(highest_loss)):
        cost += marginal_bytes[losses]
        frontier.append({"guaranteed_objects": len(inventory) - losses, "minimum_bytes": cost})
    return frontier


def observations(report):
    """Validate the paired design before collecting any times or counts."""
    inventory = {item["key"]: item for item in report["inventory"]}
    if report["schema"] != 1 or not inventory or len(inventory) != len(report["inventory"]):
        raise ValueError("Invalid archive study schema or inventory")
    object_indices = {key: i for i, key in enumerate(inventory, start=1)}
    result = []

    def add(identity, strategy, order, final_version, phase, measurement):
        outcome = measurement.get("outcome", "")
        if phase != "migration" and outcome not in ("exact", "revoked"):
            raise ValueError(f"Unknown recovery outcome for {identity['key']}")
        values = {name: measurement[name] for name in ("elapsed_ns", *COUNTERS)}
        if any(type(value) is not int or value < 0 for value in values.values()):
            raise ValueError(f"Invalid phase measurement for {identity['key']}")
        result.append(
            {
                "key": identity["key"],
                "object_index": object_indices[identity["key"]],
                "budget_bytes": report["budget_bytes"],
                "version": identity["version"],
                "size": identity["size"],
                "strategy": strategy,
                "order": order,
                "final_version": final_version,
                "phase": phase,
                "outcome": outcome,
                **values,
            }
        )

    for item in inventory.values():
        if item["outcome"] != "exact":
            raise ValueError(f"Archive inventory did not recover {item['key']}")
        add(item, "", "", "", "inventory", item)

    pairs = {}
    hashes = {}
    for row in report["rows"]:
        key, strategy = row["key"], row["strategy"]
        item = inventory[key]
        if (
            strategy not in STRATEGIES
            or (key, strategy) in pairs
            or (row["version"], row["size"]) != (item["version"], item["size"])
            or hashes.setdefault(key, row["initial_sha256"]) != row["initial_sha256"]
            or set(row["recovery"]) != set(SCENARIOS)
        ):
            raise ValueError(f"Inconsistent study pair for {key} and {strategy}")
        source, final = item["version"], row["final_version"]
        if source not in ("v1", "v2") or final not in (source, "v3"):
            raise ValueError(
                f"Unexpected rotation from {source!r} to final version {final!r} for {key}"
            )
        expected_write = item["bytes_read"] if final != source else 0
        if row["migration"]["bytes_written"] != expected_write:
            raise ValueError(f"Final version and measured rewrite cost disagree for {key}")
        pairs[key, strategy] = row["order"]
        identity = (item, strategy, row["order"], final)
        add(*identity, "migration", row["migration"])
        for scenario, revoked in REVOKED_GENERATIONS.items():
            measurement = row["recovery"][scenario]
            expected_outcome = "revoked" if final in revoked else "exact"
            outcome = measurement.get("outcome")
            if outcome != expected_outcome:
                raise ValueError(
                    f"Recovery in {scenario} disagrees with final version {final!r} for {key}: "
                    f"expected {expected_outcome!r}, recorded {outcome!r}"
                )
            add(*identity, scenario, measurement)
    expected_orders = set(range(1, len(STRATEGIES) + 1))
    for key in inventory:
        if {pairs.get((key, name)) for name in STRATEGIES} != expected_orders:
            raise ValueError(f"Incomplete or duplicated strategy order for {key}")
    return hashes, result


def aggregate(reports):
    reference = reports[0]
    required = normalize_required_ids(reference.get("required_ids", ()))
    samples = []
    for repeat, report in enumerate(reports, start=1):
        if normalize_required_ids(report.get("required_ids", ())) != required:
            raise ValueError(f"Incompatible required object IDs in run {repeat}")
        if any(
            report[k] != reference[k]
            for k in ("writer", "manifest_sha256", "environment", "budget_bytes")
        ):
            raise ValueError(
                f"Incompatible corpus, writer, reader environment or budget in run {repeat}"
            )
        hashes, rows = observations(report)
        discrete = {
            (r["key"], r["strategy"], r["phase"]): (
                r["object_index"],
                r["order"],
                r["version"],
                r["size"],
                r["final_version"],
                r["outcome"],
                *(r[k] for k in COUNTERS),
            )
            for r in rows
        }
        if repeat == 1:
            expected = hashes, discrete
        elif (hashes, discrete) != expected:
            raise ValueError(
                f"Archive identities, outcomes or resource counts differ in run {repeat}"
            )
        samples.append(rows)

    def measured_phase(strategy, phase):
        groups = [
            [row for row in run if row["strategy"] == strategy and row["phase"] == phase]
            for run in samples
        ]
        elapsed = [sum(row["elapsed_ns"] for row in group) for group in groups]
        return {
            "counts_per_run": {name: sum(row[name] for row in groups[0]) for name in COUNTERS},
            "sum_object_elapsed_ns_by_run": elapsed,
            "median_sum_object_elapsed_ns": median(elapsed),
        }

    n = len(reference["inventory"])
    frontier = single_loss_frontier(reference["inventory"], required)
    feasible = [point for point in frontier if point["minimum_bytes"] <= reference["budget_bytes"]]
    if not feasible:
        raise ValueError("The budget cannot cover the required objects")
    strategies = {}
    for strategy in STRATEGIES:
        recoveries = {}
        for scenario in SCENARIOS:
            checked = [
                r for r in samples[0] if r["strategy"] == strategy and r["phase"] == scenario
            ]
            restored = [r for r in checked if r["outcome"] == "exact"]
            if strategy == "budgeted" and scenario in SINGLE_REVOCATIONS:
                missing = required.difference(r["key"] for r in restored)
                if missing:
                    raise ValueError(
                        f"Required object {min(missing)} was not restored in {scenario}"
                    )
            recoveries[scenario] = {
                "exact": len(restored),
                "n": len(checked),
                "plaintext_bytes_restored": sum(r["size"] for r in restored),
                "plaintext_bytes_total": sum(r["size"] for r in checked),
            }
        strategies[strategy] = {
            "migration": measured_phase(strategy, "migration"),
            "recovery": recoveries,
        }

    allocation = strategies["budgeted"]
    guaranteed = min(allocation["recovery"][s]["exact"] for s in SINGLE_REVOCATIONS)
    rewritten = allocation["migration"]["counts_per_run"]["bytes_written"]
    if feasible[-1] != {"guaranteed_objects": guaranteed, "minimum_bytes": rewritten}:
        raise ValueError("Measured recovery and write volume differ from the inventory frontier")

    paired = defaultdict(list)
    for run in samples:
        times = {
            (r["key"], r["strategy"]): r["elapsed_ns"] for r in run if r["phase"] == "migration"
        }
        for key in hashes:
            paired[key].append(times[key, "full"] - times[key, "selective"])
    by_stratum = defaultdict(list)
    for item in reference["inventory"]:
        by_stratum[item["version"], item["size"]].append(median(paired[item["key"]]))
    summary = {
        "schema": 1,
        "manifest_sha256": reference["manifest_sha256"],
        "budget_bytes": reference["budget_bytes"],
        "required_ids": sorted(required),
        "required_rewrite_bytes": frontier[0]["minimum_bytes"],
        "writer": reference["writer"],
        "environment": reference["environment"],
        "runs": len(samples),
        "objects_per_run": n,
        "single_revocation_frontier": frontier,
        "planning_elapsed_ns_by_run": [report["planning_elapsed_ns"] for report in reports],
        "inventory": measured_phase("", "inventory"),
        "strategies": strategies,
        "paired_migration_full_minus_selective": [
            {
                "version": version,
                "size": size,
                "objects": len(deltas),
                "median_object_delta_ns": median(deltas),
            }
            for (version, size), deltas in sorted(by_stratum.items())
        ],
    }
    return summary, samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    paths = {path.resolve() for path in args.reports}
    if len(paths) != len(args.reports) or args.csv.resolve() in paths:
        parser.error("Use distinct paths for the source reports and CSV output")
    reports = [json.loads(path.read_text(encoding="utf-8")) for path in args.reports]
    summary, runs = aggregate(reports)
    with args.csv.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=["repeat", *runs[0][0]])
        writer.writeheader()
        for repeat, rows in enumerate(runs, start=1):
            writer.writerows({"repeat": repeat, **row} for row in rows)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
