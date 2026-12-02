import json

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLES_DIR = PROJECT_ROOT / "reports" / "tables"

FIGURES_DIR = (
    PROJECT_ROOT
    / "reports"
    / "figures"
    / "m2_1"
)


def save_figure(fig, filename):

    path = FIGURES_DIR / filename

    fig.tight_layout()

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(fig)

    assert path.is_file()

    assert path.stat().st_size > 0

    print("Generated:", filename)


def create_plot(
    data,
    columns,
    labels,
    title,
    ylabel,
    filename,
):

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    for column, label in zip(
        columns, labels
    ):

        ax.plot(
            data["radius_m"],
            data[column],
            marker="o",
            linewidth=2,
            label=label,
        )

    ax.set_title(
        title,
        fontweight="bold",
        pad=15,
    )

    ax.set_xlabel(
        "Synthetic influence radius (m)"
    )

    ax.set_ylabel(ylabel)

    ax.set_ylim(bottom=0)

    ax.grid(alpha=0.2)

    ax.legend()

    save_figure(fig, filename)


def main():

    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
    })

    with (
        TABLES_DIR / "risk_benchmark_summary.json"
    ).open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        summary = json.load(file)

    assert summary["benchmark_passed"]

    scenarios = pd.read_csv(
        TABLES_DIR
        / "risk_benchmark_scenarios.csv"
    ).sort_values("radius_m")

    searches = pd.read_csv(
        TABLES_DIR
        / "risk_benchmark_searches.csv"
    )

    assert len(searches) == (
        summary["measured_searches"]
    )

    print("=" * 65)
    print("M2.1 RISK MODEL VISUALIZATION")
    print("=" * 65)

    create_plot(
        scenarios,
        ["affected_edges", "infeasible_edges"],
        ["Affected edges", "Infeasible edges"],
        "Synthetic Risk Impact on Network",
        "Number of directed edges",
        "01_risk_impact.png",
    )

    create_plot(
        scenarios,
        ["mean_risk", "maximum_risk"],
        ["Mean risk", "Maximum risk"],
        "Synthetic Risk Intensity",
        "Normalized risk",
        "02_risk_intensity.png",
    )

    create_plot(
        scenarios,
        ["reachable_pairs", "unreachable_pairs"],
        ["Reachable pairs", "Unreachable pairs"],
        "Reachability Under Synthetic Risk",
        "Number of test pairs",
        "03_reachability.png",
    )

    create_plot(
        scenarios,
        ["risk_mapping_ms", "snapshot_update_ms"],
        ["Risk mapping", "Snapshot update"],
        "Risk Processing Performance",
        "Runtime (ms)",
        "04_processing_performance.png",
    )

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    grouped = searches.groupby(
        ["radius_m", "algorithm"]
    )["runtime_ms"].mean().unstack()

    for algorithm in grouped.columns:

        ax.plot(
            grouped.index,
            grouped[algorithm],
            marker="o",
            linewidth=2,
            label=algorithm,
        )

    ax.set_title(
        "Algorithm Runtime Under Synthetic Risk",
        fontweight="bold",
        pad=15,
    )

    ax.set_xlabel(
        "Synthetic influence radius (m)"
    )

    ax.set_ylabel(
        "Mean runtime (ms)"
    )

    ax.set_ylim(bottom=0)

    ax.grid(alpha=0.2)

    ax.legend()

    save_figure(
        fig,
        "05_algorithm_runtime.png",
    )

    print("\nFigures generated: 5")

    print("Output:", FIGURES_DIR)

    print("\nRisk visualization: PASSED")


if __name__ == "__main__":
    main()