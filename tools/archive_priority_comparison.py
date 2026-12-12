"""Compare observed recoveries on the same archives with and without required records."""

import argparse
import json
import re
from pathlib import Path

from tools.archive_budget import normalize_required_ids
from tools.archive_study_summary import SINGLE_REVOCATIONS, aggregate


def measured_policy(report, required):
    # Aggregation checks the complete design, required recoveries and the measured frontier point.
    summary, _ = aggregate([report])
    inventory = {row["key"]: row for row in report["inventory"]}
    budgeted = [row for row in report["rows"] if row["strategy"] == "budgeted"]
    identities = {}
    for row in budgeted:
        key, version, size = row["key"], row["version"], row["size"]
        ciphertext_hash = row["initial_sha256"]
        if (
            not isinstance(key, str)
            or not key.strip()
            or version not in ("v1", "v2")
            or type(size) is not int
            or size < 0
            or inventory[key]["bytes_read"] <= 0
            or not isinstance(ciphertext_hash, str)
            or not re.fullmatch(r"[a-f0-9]{64}", ciphertext_hash)
        ):
            raise ValueError("Invalid archive identity in the comparison")
        identities[key] = (version, size, inventory[key]["bytes_read"], ciphertext_hash)

    recovered = {
        scenario: {
            row["key"] for row in budgeted if row["recovery"][scenario]["outcome"] == "exact"
        }
        for scenario in SINGLE_REVOCATIONS
    }
    common = set.intersection(*recovered.values())
    for row in budgeted:
        key = row["key"]
        expected_write = inventory[key]["bytes_read"] if key in common else 0
        if row["migration"]["bytes_written"] != expected_write:
            raise ValueError(f"Recovery and measured rewrite cost disagree for {key}")
    policy = {
        "bytes_written": sum(row["migration"]["bytes_written"] for row in budgeted),
        "exact": {scenario: len(keys) for scenario, keys in recovered.items()},
        "common_objects": len(common),
        "required_ids_restored_in_both": sorted(required & common),
    }
    return identities, summary["required_rewrite_bytes"], policy


def compare(unconstrained, named):
    """Compare two representative measurements from paired, separately validated series."""
    for field in ("manifest_sha256", "budget_bytes", "writer", "environment"):
        if unconstrained[field] != named[field]:
            raise ValueError(f"Cannot pair reports with different {field}")
    manifest_hash = named["manifest_sha256"]
    if not isinstance(manifest_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", manifest_hash):
        raise ValueError("The comparison requires a SHA-256 manifest digest")
    if type(named["budget_bytes"]) is not int or named["budget_bytes"] < 0:
        raise ValueError("The comparison requires a nonnegative integer budget")
    if not named["writer"] or not named["environment"]:
        raise ValueError("The comparison requires writer and reader provenance")

    if normalize_required_ids(unconstrained.get("required_ids", ())):
        raise ValueError("The first report must be unconstrained")
    required = normalize_required_ids(named.get("required_ids", ()))
    if not required:
        raise ValueError("The second report must contain at least one required ID")
    original_inventory, _, original_policy = measured_policy(unconstrained, required)
    named_inventory, required_cost, named_policy = measured_policy(named, required)
    if original_inventory != named_inventory:
        raise ValueError("The two verified archive inventories differ")
    return {
        "schema": 1,
        "manifest_sha256": manifest_hash,
        "budget_bytes": named["budget_bytes"],
        "objects": len(named_inventory),
        "required_ids": sorted(required),
        "required_rewrite_bytes": required_cost,
        "policies": {"unconstrained": original_policy, "named": named_policy},
        "additional_bytes_written": named_policy["bytes_written"]
        - original_policy["bytes_written"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unconstrained", type=Path)
    parser.add_argument("named", type=Path)
    args = parser.parse_args()
    reports = [
        json.loads(path.read_text(encoding="utf-8")) for path in (args.unconstrained, args.named)
    ]
    print(json.dumps(compare(*reports), indent=2))


if __name__ == "__main__":
    main()
