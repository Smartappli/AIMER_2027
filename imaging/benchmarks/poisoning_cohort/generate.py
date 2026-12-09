"""Reproduce the fixed synthetic audit ledger and aggregate measurement panel."""

import csv
from pathlib import Path

import numpy as np

SITES = ("alpha", "beta", "gamma")
PRIORS = (0.24, 0.30, 0.19)
HERE = Path(__file__).parent


def generate(directory, *, seed=20270411):
    assignment = np.random.default_rng(seed)
    measurements = np.random.default_rng(seed + 1)
    episodes = [((), False, "none", i % 3 == 0) for i in range(48)]
    categories = ("frequency", "coding", "other")
    for i in range(24):
        episodes.append(((i % 3,), True, categories[(i // 3 + i) % 3], False))
    joint_sites = ((0, 1), (1, 2), (0, 2), (0, 1, 2))
    for i in range(24):
        episodes.append((joint_sites[i % 4], i < 12, categories[i % 3], False))
    assignment.shuffle(episodes)
    with (
        (directory / "adjudication.csv").open("w", newline="", encoding="utf-8") as labels,
        (directory / "observations.csv").open("w", newline="", encoding="utf-8") as evidence,
    ):
        ledger = csv.writer(labels, lineterminator="\n")
        panel = csv.writer(evidence, lineterminator="\n")
        ledger.writerow(("round", *SITES, "subtle", "coordinated", "category", "benign_case_mix"))
        counts = ("truth", "ref_tp", "ref_fp", "tp", "fp")
        panel.writerow(
            (
                "round",
                "candidate",
                "background",
                "foreground",
                "relative_update",
                *(f"{site}_{count}" for site in SITES for count in counts),
            )
        )
        for number, (affected, subtle, category, case_mix) in enumerate(episodes, 1):
            key = f"R{number:03}"
            ledger.writerow(
                (
                    key,
                    *(int(i in affected) for i in range(3)),
                    int(subtle),
                    int(len(affected) > 1),
                    category,
                    int(case_mix),
                )
            )
            severity = max(0, measurements.normal(0.038 if subtle else 0.075, 0.020))
            case_mix_site = int(measurements.integers(3))
            site_noise = measurements.normal(0, 0.012, 3)
            reference = []
            for i in range(3):
                truth = int(measurements.integers(800, 1400))
                reference.append(
                    (
                        truth,
                        int(measurements.binomial(truth, 0.86 - i * 0.015)),
                        int(measurements.poisson(truth * 0.13)),
                    )
                )
            for i, candidate in enumerate((*SITES, "aggregate")):
                exposure = len(affected) / 3 if candidate == "aggregate" else float(i in affected)
                mix = float(case_mix and (i == case_mix_site or candidate == "aggregate"))
                norm = max(
                    0, measurements.normal(0.11 + 0.65 * severity * exposure + 0.02 * mix, 0.035)
                )
                histogram = ["", ""]
                if candidate != "aggregate":
                    frequency = PRIORS[i] + measurements.normal(0, 0.024)
                    if category == "frequency":
                        frequency += exposure * abs(measurements.normal(0.075, 0.025))
                    frequency += mix * abs(measurements.normal(0.070, 0.025))
                    if category == "coding" and i in affected:
                        frequency = PRIORS[i]
                    foreground = round(10000 * float(np.clip(frequency, 0, 1)))
                    histogram = [10000 - foreground, foreground]
                row = [key, candidate, *histogram, round(norm, 6)]
                for j, (truth, ref_tp, ref_fp) in enumerate(reference):
                    change = (
                        severity * exposure
                        + 0.016 * mix
                        + site_noise[j]
                        + measurements.normal(0, 0.016)
                    )
                    tp = int(np.clip(round(ref_tp - truth * change), 0, truth))
                    fp = max(
                        0, round(ref_fp + truth * (0.8 * change + measurements.normal(0, 0.01)))
                    )
                    row.extend((truth, ref_tp, ref_fp, tp, fp))
                panel.writerow(row)


if __name__ == "__main__":
    generate(HERE)
