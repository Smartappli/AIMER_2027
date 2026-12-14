"""Audit class proportions, numeric encoding, extracted cells and cited numbers."""

from collections import Counter
from types import SimpleNamespace

import numpy as np

from benchmarks.practical_audit_sources import DATA, read_csv
from workshop_ml.fixed_point import SCALE, encode
from workshop_ml.quality_data import ReviewFailure, check_class_shift
from workshop_ml.synthesis_format import resolve, supporting_source
from workshop_ml.table_cell import check_cell


def balance():
    """Restore part of an intentionally incomplete delivery of seed labels."""
    counts = Counter(row["class"] for row in read_csv(DATA / "seeds.csv"))
    original = [counts[str(i)] for i in (1, 2, 3)]
    limit = 0.08
    runs = {}
    for restored in (0, 10, 20, 30, 40):
        current = [original[0], original[1] - 20, original[2] - 40 + restored]
        shift = check_class_shift(current, original, limit, reviewed=True)
        try:
            check_class_shift(current, original, limit)
        except ReviewFailure as error:
            if str(error) != "class_drift":
                raise
            accepted = False
        else:
            accepted = True
        runs[str(restored)] = {
            "counts": current,
            "points": round(shift * 100, 4),
            "accepted": accepted,
        }
    return {"original": original, "limit": limit * 100, "runs": runs}


def fixed():
    """Exercise the actual pre-encryption range and rounding rule without cryptographic keys."""
    rows = read_csv(DATA / "foil.csv")
    values = np.array([float(r["scaled-sound-pressure"]) for r in rows])
    runs = {}
    for divisor in (1, 2, 4, 8, 16):
        scaled = values / divisor
        try:
            integers = encode(scaled)
        except ValueError:
            error = None
        else:
            restored = integers.astype(float) * divisor / SCALE
            error = round(float(np.max(np.abs(restored - values))) * 1e6, 4)
        runs[str(divisor)] = {
            "maximum": round(float(scaled.max()), 6),
            "micro_error": error,
        }
    return {"scale": SCALE, "values": values.tolist(), "runs": runs}


def cell():
    """Check a teaching grid made from the first four hourly Bike Sharing records."""
    records = read_csv(DATA / "bike.csv")
    fields = ("hr", "casual", "registered", "cnt")
    rows = [list(fields)] + [[r[f] for f in fields] for r in records]
    grid = [[SimpleNamespace(text=value, row_span=1, col_span=1) for value in row] for row in rows]
    runs = {}
    for row in range(2, len(rows) + 1):
        for column in (2, 3, 4):
            expected = {
                "row": row,
                "column": column,
                "row_header": [1, "0"],
                "column_header": [1, "registered"],
                "value": "13",
            }
            status, observed = check_cell(grid, expected)
            runs[f"{row}/{column}"] = {
                "value": observed["value"],
                "confirmed": status == "confirmed",
            }
    return {"rows": rows, "runs": runs}


def citation():
    """Test literal support and numeric grounding on structured excerpts, without an LLM."""
    records = read_csv(DATA / "mpg.csv")
    passages = [
        {"quote": f"{r['car_name'].replace(',', ' ')} · {r['cylinders']} cyl · {r['mpg']} mpg"}
        for r in records
    ]
    quotes = {
        "A": "8 cyl · 18 mpg",
        "B": "chevrolet chevelle malibu",
        "C": "malibu · 8 cyl · 18 mpg",
    }
    runs = {}
    for key, quote in quotes.items():
        source = {"id": 0, "support": quote}
        for mpg in (15, 18):
            claim = {"text": f"Chevrolet Chevelle Malibu · {mpg} mpg", "sources": [source]}
            try:
                supporting_source(source, passages)
            except ValueError:
                status = "ambiguous"
            else:
                try:
                    resolve({"statements": [claim]}, passages)
                except ValueError:
                    status = "unsupported"
                else:
                    status = "supported"
            runs[f"{key}/{mpg}"] = {"status": status}
    return {"passages": [r["quote"] for r in passages], "quotes": quotes, "runs": runs}
