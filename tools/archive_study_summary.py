"""Compare paired archive study reports and export one CSV row per measured phase."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

STRATEGIES = ("retain", "selective", "budgeted", "full")
SCENARIOS = ("baseline", "revoke_v1", "revoke_v2", "revoke_v1_v2")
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


def single_loss_frontier(inventory):
    """Reconstruct the minimum rewrite cost of each guarantee from the verified inventory."""
    generations = defaultdict(list)
    for record in inventory:
        generations[record["version"]].append(record["bytes_read"])
    highest_loss = max(map(len, generations.values()))
    marginal_bytes = [0] * highest_loss
    for sizes in generations.values():
        for rank, size in enumerate(sorted(sizes), start=1):
            # Buying the next cheapest member reduces this group's maximum loss by one.
            marginal_bytes[len(sizes) - rank] += size
    frontier = [{"guaranteed_objects": len(inventory) - highest_loss, "minimum_bytes": 0}]
    cost = 0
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
        pairs[key, strategy] = row["order"]
        identity = (item, strategy, row["order"], row["final_version"])
        add(*identity, "migration", row["migration"])
        for scenario in SCENARIOS:
            add(*identity, scenario, row["recovery"][scenario])
    expected_orders = set(range(1, len(STRATEGIES) + 1))
    for key in inventory:
        if {pairs.get((key, name)) for name in STRATEGIES} != expected_orders:
            raise ValueError(f"Incomplete or duplicated strategy order for {key}")
    return hashes, result


def aggregate(reports):
    reference = reports[0]
    samples = []
    for repeat, report in enumerate(reports, start=1):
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
    strategies = {}
    for strategy in STRATEGIES:
        recoveries = {}
        for scenario in SCENARIOS:
            checked = [
                r for r in samples[0] if r["strategy"] == strategy and r["phase"] == scenario
            ]
            restored = [r for r in checked if r["outcome"] == "exact"]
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

    frontier = single_loss_frontier(reference["inventory"])
    feasible = [point for point in frontier if point["minimum_bytes"] <= reference["budget_bytes"]]
    allocation = strategies["budgeted"]
    guaranteed = min(allocation["recovery"][s]["exact"] for s in ("revoke_v1", "revoke_v2"))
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
