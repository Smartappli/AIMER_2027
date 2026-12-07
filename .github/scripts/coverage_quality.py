"""Publish the coverage.py totals and enforce the floor on lines and branches."""

import json
import os
from pathlib import Path
from typing import cast

from coverage import Coverage


def read_counts(path: Path) -> dict[str, tuple[int, int]]:
    report = json.loads(path.read_text(encoding="utf-8"))
    if not report["meta"]["branch_coverage"]:
        raise ValueError("La mesure doit inclure les branches.")
    totals = report["totals"]
    lines = totals["covered_lines"], totals["num_statements"]
    branches = totals["covered_branches"], totals["num_branches"]
    return {
        "Lignes": lines,
        "Branches": branches,
        "Global": (lines[0] + branches[0], lines[1] + branches[1]),
    }


def summarize(
    counts: dict[str, tuple[int, int]], previous: dict[str, tuple[int, int]], threshold: float
) -> tuple[str, bool]:
    rows = [
        "### Couverture Python",
        "",
        f"Seuil requis pour les lignes et les branches **{threshold:g} %**.",
        "",
        "| Mesure | Couvert / total | Couverture | Écart (points) |",
        "| --- | ---: | ---: | ---: |",
    ]
    failed = []
    for name, (covered, total) in counts.items():
        value = f"{100 * covered / total:.2f} %" if total else "—"
        old_covered, old_total = previous.get(name, (0, 0))
        delta = "—"
        if total and old_total:
            delta = f"{100 * (covered / total - old_covered / old_total):+.2f}"
        rows.append(f"| {name} | {covered} / {total} | {value} | {delta} |")
        if covered * 100 < threshold * total:
            failed.append(name)

    if not previous:
        rows.extend(["", "Aucune mesure de référence disponible pour ce commit."])
    if failed:
        rows.extend(["", f"Seuil non atteint pour {', '.join(failed)}."])
    return "\n".join(rows) + "\n", not failed


def main() -> int:
    coverage = Coverage()
    coverage.load()
    if not coverage.get_data().measured_files():
        raise SystemExit("Aucune donnée de couverture. Exécutez d’abord la suite Django.")

    coverage.report(skip_empty=True)
    path = Path(cast(str, coverage.get_option("json:output")))
    path.parent.mkdir(parents=True, exist_ok=True)
    coverage.json_report(outfile=str(path))
    counts = read_counts(path)
    if not counts["Lignes"][1]:
        raise SystemExit("Aucune ligne de code mesurée.")

    previous = {}
    if reference := os.environ.get("COVERAGE_BASE_REPORT"):
        try:
            previous = read_counts(Path(reference))
        except (OSError, KeyError, ValueError) as error:
            print(f"Rapport de référence inutilisable ({error}).")

    threshold = cast(float, coverage.get_option("report:fail_under"))
    summary, passed = summarize(counts, previous, threshold)
    print(summary)
    if destination := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(destination).open("a", encoding="utf-8") as stream:
            stream.write(summary)
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
