"""Plot recoverability of the study corpus under either single-source revocation."""

import argparse
import json
from pathlib import Path

from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator


def decimal_mb(value):
    return f"{value / 1_000_000:.6f}".rstrip("0").rstrip(".").replace(".", ",")


def plot(summary, output):
    frontier = summary["single_revocation_frontier"]
    costs = [row["minimum_bytes"] for row in frontier]
    counts = [row["guaranteed_objects"] for row in frontier]
    budget = summary["budget_bytes"]
    recovery = summary["strategies"]["budgeted"]["recovery"]
    observed = min(recovery[name]["exact"] for name in ("revoke_v1", "revoke_v2"))
    guaranteed = max(count for cost, count in zip(costs, counts, strict=True) if cost <= budget)
    if guaranteed != observed:
        raise ValueError("Measured recovery at the tested budget disagrees with the frontier")

    fig, ax = plt.subplots(figsize=(8.8, 5.2), layout="constrained")
    right = max(costs[-1], budget, 1) * 1.06 / 1_000_000
    ax.step(
        [c / 1_000_000 for c in costs] + [right],
        counts + counts[-1:],
        where="post",
        color="#186478",
        linewidth=2.2,
    )
    ax.set(
        xlim=(0, right),
        ylim=(0, max(counts[-1] * 1.14, 1)),
        xlabel="Budget de réécriture (Mo décimaux)",
        ylabel=f"Dossiers garantis (sur {summary['objects_per_run']})",
    )
    ax.set_title("Restauration après révocation de la clé v1 ou v2", loc="left", pad=12)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
    ax.xaxis.set_major_formatter(lambda value, _: f"{value:g}".replace(".", ","))
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.spines[["top", "right"]].set_visible(False)

    x = budget / 1_000_000
    ax.axvline(x, color="#a04a21", linewidth=1.2, linestyle="--")
    ax.scatter(x, observed, color="#a04a21", zorder=4)
    side = "right" if x >= 0.4 * right else "left"
    ax.annotate(
        f"Plafond de {decimal_mb(budget)} Mo\n{observed} dossiers garantis",
        xy=(x, observed),
        xytext=(-12 if side == "right" else 12, -38),
        textcoords="offset points",
        ha=side,
        va="top",
        color="#84401e",
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5},
        arrowprops={"arrowstyle": "-", "color": "#a04a21"},
    )
    next_step = next(((c, n) for c, n in zip(costs, counts, strict=True) if c > budget), None)
    if next_step:
        cost, count = next_step
        x = cost / 1_000_000
        side = "left" if x <= 0.65 * right else "right"
        ax.scatter(x, count, facecolor="white", edgecolor="#186478", zorder=4)
        ax.annotate(
            f"{count} dossiers dès {decimal_mb(cost)} Mo",
            xy=(x, count),
            xytext=(12 if side == "left" else -12, 21),
            textcoords="offset points",
            ha=side,
            color="#124f60",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5},
            arrowprops={"arrowstyle": "-", "color": "#186478"},
        )
    fig.savefig(output, dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plot(json.loads(args.summary.read_text(encoding="utf-8")), args.output)
