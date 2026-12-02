import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLES_DIR = PROJECT_ROOT / "reports" / "tables"

FIGURES_DIR = (
    PROJECT_ROOT / "reports" / "figures" / "m2_2"
)

SCENARIOS = {
    "fire_increasing_v1": "Increasing",
    "fire_recovery_v1": "Recovery",
    "fire_fluctuating_v1": "Fluctuating",
}

SCENARIO_COLORS = {
    "fire_increasing_v1": "#D97706",
    "fire_recovery_v1": "#2563EB",
    "fire_fluctuating_v1": "#059669",
}

ALGORITHMS = [
    "Dijkstra",
    "A* Original",
    "A* Cached",
]

ALGORITHM_COLORS = [
    "#64748B",
    "#2563EB",
    "#059669",
]


def configure_style():

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.labelsize": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })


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


def plot_scenario_metric(
    snapshots,
    column,
    title,
    ylabel,
    filename,
    upper_limit=None,
):

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    for scenario_id, label in SCENARIOS.items():

        group = snapshots[
            snapshots["scenario_id"] == scenario_id
        ].sort_values("step")

        assert not group.empty

        ax.plot(
            group["step"],
            group[column],
            marker="o",
            linewidth=2,
            label=label,
            color=SCENARIO_COLORS[scenario_id],
        )

    ax.set_title(
        title,
        fontweight="bold",
        pad=15,
    )

    ax.set_xlabel("Simulation step")
    ax.set_ylabel(ylabel)

    ax.set_xticks(
        sorted(snapshots["step"].unique())
    )

    ax.set_ylim(bottom=0)

    if upper_limit is not None:
        ax.set_ylim(top=upper_limit)

    ax.grid(alpha=0.2)
    ax.legend()

    save_figure(fig, filename)


def plot_network_impact(snapshots):

    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 5.5),
    )

    metrics = [
        ("affected_edges", "Affected edges"),
        ("infeasible_edges", "Infeasible edges"),
    ]

    for ax, (column, title) in zip(
        axes, metrics
    ):

        for scenario_id, label in SCENARIOS.items():

            group = snapshots[
                snapshots["scenario_id"] == scenario_id
            ].sort_values("step")

            ax.plot(
                group["step"],
                group[column],
                marker="o",
                linewidth=2,
                label=label,
                color=SCENARIO_COLORS[scenario_id],
            )

        ax.set_title(
            title,
            fontweight="bold",
        )

        ax.set_xlabel("Simulation step")
        ax.set_ylabel("Number of directed edges")

        ax.set_xticks(
            sorted(snapshots["step"].unique())
        )

        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.2)
        ax.legend()

    fig.suptitle(
        "Temporal Synthetic Risk Impact",
        fontsize=16,
        fontweight="bold",
    )

    save_figure(
        fig,
        "03_network_impact.png",
    )


def plot_feasibility_transitions(snapshots):

    grouped = snapshots.groupby(
        "scenario_id"
    )[
        [
            "newly_infeasible_edges",
            "newly_feasible_edges",
        ]
    ].sum()

    labels = list(SCENARIOS.values())

    excluded = [
        grouped.loc[
            scenario_id,
            "newly_infeasible_edges",
        ]
        for scenario_id in SCENARIOS
    ]

    recovered = [
        grouped.loc[
            scenario_id,
            "newly_feasible_edges",
        ]
        for scenario_id in SCENARIOS
    ]

    positions = list(range(len(labels)))

    width = 0.35

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    first = ax.bar(
        [x - width / 2 for x in positions],
        excluded,
        width,
        label="Newly infeasible",
        color="#D97706",
    )

    second = ax.bar(
        [x + width / 2 for x in positions],
        recovered,
        width,
        label="Newly feasible",
        color="#059669",
    )

    ax.bar_label(first, fmt="%.0f", padding=4)
    ax.bar_label(second, fmt="%.0f", padding=4)

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)

    ax.set_title(
        "Feasibility Transition Events",
        fontweight="bold",
        pad=15,
    )

    ax.set_ylabel("Number of transition events")

    ax.set_ylim(
        0,
        max(max(excluded), max(recovered), 1) * 1.3,
    )

    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    ax.legend()

    save_figure(
        fig,
        "04_feasibility_transitions.png",
    )


def plot_algorithm_metric(
    summary,
    metric,
    title,
    ylabel,
    filename,
    decimals=3,
):

    values = [
        summary["algorithms"][name][metric]
        for name in ALGORITHMS
    ]

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    bars = ax.bar(
        ALGORITHMS,
        values,
        color=ALGORITHM_COLORS,
        width=0.58,
    )

    ax.bar_label(
        bars,
        fmt=f"%.{decimals}f",
        padding=5,
    )

    ax.set_title(
        title,
        fontweight="bold",
        pad=15,
    )

    ax.set_ylabel(ylabel)

    ax.set_ylim(
        0,
        max(max(values), 1e-9) * 1.25,
    )

    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)

    save_figure(fig, filename)


def main():

    configure_style()

    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    snapshots = pd.read_csv(
        TABLES_DIR
        / "temporal_optimization_snapshots.csv"
    )

    searches = pd.read_csv(
        TABLES_DIR
        / "temporal_optimization_searches.csv"
    )

    with (
        TABLES_DIR
        / "temporal_optimization_summary.json"
    ).open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        summary = json.load(file)

    assert summary["benchmark_passed"]

    assert summary["simulation_only"]

    assert not summary[
        "vehicle_movement_simulated"
    ]

    assert len(snapshots) == (
        summary["total_snapshots"]
    )

    assert len(searches) == (
        summary["measured_searches"]
    )

    assert set(snapshots["scenario_id"]) == (
        set(SCENARIOS)
    )

    print("=" * 65)
    print("M2.2 TEMPORAL SIMULATION VISUALIZATION")
    print("=" * 65)

    plot_scenario_metric(
        snapshots,
        "intensity",
        "Synthetic Scenario Intensity",
        "Normalized intensity",
        "01_scenario_intensity.png",
        upper_limit=1.1,
    )

    plot_scenario_metric(
        snapshots,
        "mean_risk",
        "Temporal Mean Synthetic Risk",
        "Mean normalized risk",
        "02_temporal_mean_risk.png",
    )

    plot_network_impact(snapshots)

    plot_feasibility_transitions(snapshots)

    plot_scenario_metric(
        snapshots,
        "dijkstra_route_changes",
        "Optimal Path Changes Across Snapshots",
        "Number of path changes",
        "05_temporal_path_changes.png",
    )

    plot_algorithm_metric(
        summary,
        "mean_runtime_ms",
        "Temporal Optimization Runtime",
        "Mean runtime (ms)",
        "06_algorithm_runtime.png",
    )

    plot_algorithm_metric(
        summary,
        "mean_expanded_nodes",
        "Search Efficiency Across Temporal States",
        "Mean expanded nodes",
        "07_expanded_nodes.png",
    )

    expected_files = [
        "01_scenario_intensity.png",
        "02_temporal_mean_risk.png",
        "03_network_impact.png",
        "04_feasibility_transitions.png",
        "05_temporal_path_changes.png",
        "06_algorithm_runtime.png",
        "07_expanded_nodes.png",
    ]

    for filename in expected_files:

        path = FIGURES_DIR / filename

        assert path.is_file()
        assert path.stat().st_size > 0

    print("\nFigures generated:", len(expected_files))

    print("Output directory:", FIGURES_DIR)

    print("\nTemporal visualization: PASSED")


if __name__ == "__main__":
    main()