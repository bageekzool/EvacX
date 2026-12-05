import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from experiments.multi_hazard_integration import (
    create_test_graph,
)


ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = ROOT / "reports" / "tables"
FIGURE_DIR = ROOT / "reports" / "figures" / "m4_1"

DPI = 300


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save_figure(fig, filename):

    FIGURE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = FIGURE_DIR / filename

    fig.tight_layout()

    fig.savefig(
        path,
        dpi=DPI,
        bbox_inches="tight",
    )

    plt.close(fig)

    print(
        f"Saved: {filename} "
        f"({path.stat().st_size:,} bytes)"
    )

    return path


def load_results():

    summary = json.loads(
        (
            TABLE_DIR
            / "final_simulation_summary.json"
        ).read_text(encoding="utf-8-sig")
    )

    require(
        summary["simulation_passed"] is True,
        "Simulation validation failed.",
    )

    require(
        summary["simulation_only"] is True,
        "Expected simulation-only results.",
    )

    searches = pd.read_csv(
        TABLE_DIR / "final_simulation_searches.csv"
    )

    decisions = pd.read_csv(
        TABLE_DIR / "final_simulation_decisions.csv"
    )

    overall = pd.read_csv(
        TABLE_DIR / "final_simulation_overall.csv"
    )

    require(
        len(searches) == 252,
        "Unexpected search count.",
    )

    require(
        len(decisions) == 378,
        "Unexpected decision count.",
    )

    require(
        len(overall) == 3,
        "Unexpected policy count.",
    )

    require(
        np.allclose(
            searches["objective"],
            searches["reference_objective"],
            atol=1e-8,
        ),
        "Objective validation failed.",
    )

    print("Source validation: PASSED")

    return searches, decisions, overall


def plot_network():

    graph, distances = create_test_graph()

    positions = {
        "A": (0, 1),
        "B": (1, 2),
        "C": (2, 1),
        "D": (1, 0),
        "E": (3, 1),
    }

    fig, ax = plt.subplots(figsize=(10, 6))

    nx.draw_networkx_nodes(
        graph,
        positions,
        node_size=1100,
        node_color="#DBEAFE",
        edgecolors="#2563EB",
        ax=ax,
    )

    nx.draw_networkx_labels(
        graph,
        positions,
        font_size=13,
        font_weight="bold",
        ax=ax,
    )

    nx.draw_networkx_edges(
        graph,
        positions,
        arrows=True,
        arrowsize=20,
        node_size=1100,
        connectionstyle=[
            "arc3,rad=0.08",
            "arc3,rad=-0.20",
        ],
        edge_color="#64748B",
        ax=ax,
    )

    ax.set_title(
        "Abstract Directed Test Network"
    )

    ax.text(
        0.5,
        -0.06,
        "Educational network: "
        "5 nodes, 7 directed edges",
        transform=ax.transAxes,
        ha="center",
    )

    ax.set_axis_off()

    return save_figure(
        fig,
        "01_synthetic_network.png",
    )


def plot_temporal_objective(decisions):

    selected = decisions[
        (decisions["weight_id"] == "default")
        & (
            decisions["scenario_id"]
            == "fire_fluctuating_v1"
        )
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    for policy in (
        "always_best",
        "threshold_5pct",
    ):

        group = selected[
            selected["policy_id"] == policy
        ].sort_values("step")

        ax.plot(
            group["step"],
            group["selected_cost"],
            marker="o",
            linewidth=2,
            label=policy,
        )

    ax.set_title(
        "Temporal Objective Comparison"
    )

    ax.set_xlabel("Simulation Step")
    ax.set_ylabel("Objective Value")

    ax.set_xticks(range(7))
    ax.legend()
    ax.grid(alpha=0.25)

    return save_figure(
        fig,
        "02_temporal_objective.png",
    )


def plot_algorithms(searches):

    table = (
        searches.groupby("algorithm")
        ["objective"]
        .sum()
    )

    fig, ax = plt.subplots(figsize=(9, 6))

    bars = ax.bar(
        table.index,
        table.values,
    )

    ax.bar_label(
        bars,
        fmt="%.4f",
        padding=4,
    )

    ax.set_ylim(
        0,
        table.max() * 1.2,
    )

    ax.set_title(
        "Search Algorithm Objective Comparison"
    )

    ax.set_ylabel(
        "Total Objective Value"
    )

    ax.grid(axis="y", alpha=0.25)

    return save_figure(
        fig,
        "03_algorithm_comparison.png",
    )


def plot_policies(overall):

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        overall["policy_id"],
        overall["switches"],
    )

    ax.bar_label(
        bars,
        fmt="%.0f",
        padding=4,
    )

    ax.set_ylim(
        0,
        overall["switches"].max() * 1.25,
    )

    ax.set_title(
        "Dynamic Policy Switch Comparison"
    )

    ax.set_ylabel("Number of Switches")

    ax.grid(axis="y", alpha=0.25)

    return save_figure(
        fig,
        "04_dynamic_policy_comparison.png",
    )


def plot_weights(decisions):

    table = (
        decisions.groupby(
            ["weight_id", "policy_id"]
        )["changed"]
        .sum()
        .unstack()
        .reindex([
            "distance_priority",
            "default",
            "risk_priority",
        ])
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    table.plot.bar(
        ax=ax,
        rot=0,
    )

    ax.set_title(
        "Switch Counts Under Different Weights"
    )

    ax.set_xlabel("Weight Configuration")
    ax.set_ylabel("Number of Switches")

    ax.legend(title="Policy")
    ax.grid(axis="y", alpha=0.25)

    return save_figure(
        fig,
        "05_weight_comparison.png",
    )


def plot_hazards(decisions):

    table = (
        decisions.groupby(
            ["hazard_type", "policy_id"]
        )["changed"]
        .sum()
        .unstack()
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    table.plot.bar(
        ax=ax,
        rot=0,
    )

    ax.set_title(
        "Synthetic Hazard Policy Comparison"
    )

    ax.set_xlabel("Synthetic Hazard Type")
    ax.set_ylabel("Number of Switches")

    ax.legend(title="Policy")
    ax.grid(axis="y", alpha=0.25)

    return save_figure(
        fig,
        "06_hazard_comparison.png",
    )


def main():

    print("=" * 70)
    print("M4.1.5 - FINAL SIMULATION VISUALIZATION")
    print("=" * 70)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
    })

    searches, decisions, overall = load_results()

    paths = [
        plot_network(),
        plot_temporal_objective(decisions),
        plot_algorithms(searches),
        plot_policies(overall),
        plot_weights(decisions),
        plot_hazards(decisions),
    ]

    require(
        len(paths) == 6,
        "Unexpected figure count.",
    )

    figures = []

    for path in paths:

        require(
            path.is_file()
            and path.stat().st_size > 0,
            f"Invalid figure: {path}",
        )

        image = plt.imread(path)

        height, width = image.shape[:2]

        require(
            height > 0 and width > 0,
            "Invalid image dimensions.",
        )

        figures.append({
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "width_pixels": int(width),
            "height_pixels": int(height),
        })

    summary = {
        "stage": "M4.1.5",
        "simulation_only": True,

        "number_of_figures": len(figures),
        "figure_dpi": DPI,

        "source_search_evaluations": len(searches),
        "source_policy_decisions": len(decisions),

        "source_validation_passed": True,
        "image_readability_passed": True,

        "synthetic_graph_visualized": True,
        "real_road_integration_tested": False,
        "vehicle_movement_simulated": False,
        "physical_hazard_model": False,
        "real_world_safety_validated": False,

        "figures": figures,

        "visualization_passed": True,
    }

    output = (
        TABLE_DIR
        / "final_visualization_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print(
        "\nFinal simulation visualization: PASSED"
    )


if __name__ == "__main__":
    main()