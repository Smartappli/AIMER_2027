"""Reopen three prespecified subsets of the same synthetic archive under a fixed budget."""

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.archive_migration import corpus_file, run_study
from tools.archive_study_summary import COUNTERS, SCENARIOS, observations

BUDGET = 8_728_296


def summarize(report):
    observations(report)
    rows = [r for r in report["rows"] if r["strategy"] == "budgeted"]
    required = set(report["required_ids"])
    scenarios = {}
    for scenario in SCENARIOS:
        restored = {r["key"] for r in rows if r["recovery"][scenario]["outcome"] == "exact"}
        phases = [r["recovery"][scenario] for r in rows]
        scenarios[scenario] = {
            "exact_objects": len(restored),
            "missing_required_ids": sorted(required - restored),
            "sum_object_elapsed_ns": sum(phase["elapsed_ns"] for phase in phases),
            **{name: sum(phase[name] for phase in phases) for name in COUNTERS},
        }
    return {
        "subset_manifest_sha256": report["manifest_sha256"],
        "versions": dict(Counter(r["version"] for r in rows)),
        "payload_sizes": dict(sorted(Counter(r["size"] for r in rows).items())),
        "migration": {name: sum(r["migration"][name] for r in rows) for name in COUNTERS},
        "recovery": scenarios,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("required_ids", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.corpus.resolve(strict=True)
    raw = corpus_file(root, "manifest.json").read_bytes()
    manifest = json.loads(raw)
    required = set(args.required_ids.read_text(encoding="utf-8").splitlines())
    if len(required) != 4 or len(manifest["records"]) != 24:
        parser.error("Expected the historical corpus of 24 records and four priority IDs")
    if args.output.resolve().is_relative_to(root):
        parser.error("Place the output outside the original corpus")
    results = {
        "source_manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "writer": manifest["writer"],
        "required_ids": sorted(required),
        "budget_bytes": BUDGET,
        "subsets": {},
    }
    for name in ("full", "omit_small_v1", "omit_medium_and_nonpriority_large_v2"):
        with TemporaryDirectory() as working:
            target = Path(working)
            records = []
            for record in manifest["records"]:
                size, version = record["size"], record["version"]
                if name == "omit_small_v1" and version == "v1" and size == 4096:
                    continue
                if name == "omit_medium_and_nonpriority_large_v2" and version == "v2":
                    if size == 65536 or (size == 2097169 and record["key"] not in required):
                        continue
                filename = corpus_file(root, record["file"])
                shutil.copyfile(filename, target / filename.name)
                records.append({**record, "file": filename.name})
            (target / "manifest.json").write_text(
                json.dumps({**manifest, "records": records}, indent=2) + "\n", encoding="utf-8"
            )
            report = run_study(target, BUDGET, required_ids=required)
            results["subsets"][name] = summarize(report)
            results["reader"] = report["environment"]
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
