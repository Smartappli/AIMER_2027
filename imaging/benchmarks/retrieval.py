"""Compare paper rankings on a versioned set of public queries and relevance judgments."""

import argparse
import json
import os
import statistics
import time
from pathlib import Path

from workshop_ml.retrieval import ranked_papers
from workshop_ml.terminology import connect

REFERENCE = Path(__file__).with_name("retrieval_reference.json")


def evaluate(db, cases, k=5):
    modes = {}
    for mode in ("lexical", "hybrid", "graph"):
        rows = []
        for case in cases:
            start = time.perf_counter()
            ids, _ = ranked_papers(db, case["query"], mode, limit=k)
            expected = set(case["expected"])
            ranks = [i for i, pid in enumerate(ids[:k], 1) if pid in expected]
            rows.append(
                {
                    "case": case["id"],
                    "group": case["group"],
                    "ids": ids[:k],
                    "recall": len(ranks) / len(expected),
                    "rr": 1 / min(ranks) if ranks else 0,
                    "ms": round((time.perf_counter() - start) * 1000, 2),
                }
            )
        modes[mode] = {
            "recall_at_k": statistics.mean(r["recall"] for r in rows),
            "mrr_at_k": statistics.mean(r["rr"] for r in rows),
            "cases": rows,
        }
    (fingerprint,) = db.execute("SELECT fingerprint FROM kb.catalog").fetchone()
    vocabulary = db.execute("SELECT version,fingerprint FROM kb.vocabulary_release").fetchone()
    return {
        "k": k,
        "corpus": fingerprint,
        "vocabulary": vocabulary,
        "commit": os.getenv("BENCHMARK_COMMIT", ""),
        "modes": modes,
    }


def save(result, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=REFERENCE)
    parser.add_argument("--output", type=Path, default=Path("reports/retrieval/run.json"))
    args = parser.parse_args()
    with connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        save(evaluate(db, json.loads(args.cases.read_text(encoding="utf-8"))), args.output)
