"""Exercise review quorums and the public search vocabulary on offline samples."""

import csv
from itertools import product
from pathlib import Path

from workshop_ml.guardrails import public_topic
from workshop_ml.review_evidence import holdout_votes, release_decision

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data" / "decisions"
TERMS = ("microscopy", "nuclei", "segmentation", "ALPHA_17")


def quorum():
    """One observation per station, so MAE equals the single absolute error."""
    with (DATA / "stations.csv").open(encoding="ascii", newline="") as stream:
        samples = list(csv.DictReader(stream))
    prediction = 4
    stations = [{"name": row["station"], "observed": int(row["PM2.5"])} for row in samples]
    runs = []
    for tolerance, required in product(range(6), (2, 3)):
        code = "mae" if required == 2 else "three_sites.mae"
        sites = {}
        for station in stations:
            warning = abs(station["observed"] - prediction) > tolerance
            sites[station["name"]] = {"reasons": [], "holdout_warnings": [code] if warning else []}
        votes = holdout_votes(sites)
        runs.append(
            {
                "tolerance": tolerance,
                "quorum": required,
                "voters": votes[0].sites if votes else [],
                "decision": release_decision(sites),
            }
        )
    return {"stations": stations, "prediction": prediction, "runs": runs}


def topic():
    """Check all allowed selections locally. Never contact a search service."""
    runs = []
    for selected in product((False, True), repeat=len(TERMS)):
        query = " ".join(word for word, keep in zip(TERMS, selected, strict=True) if keep)
        runs.append({"local": query, "public": public_topic(query)})
    return {"image": "decisions/microscopy.png", "terms": list(TERMS), "runs": runs}
