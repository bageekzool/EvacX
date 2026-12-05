import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = ROOT / "reports" / "tables"
FIGURE_DIR = ROOT / "reports" / "figures" / "m3_2"

DPI = 300
TOL = 1e-8

BLUE = "#2563EB"
GREEN = "#059669"
ORANGE = "#D97706"
GRAY = "#64748B"
RED = "#DC2626"


def require(condition, message):

    if not condition:
        raise ValueError(message)


def read_csv(name):

    return pd.read_csv(TABLE_DIR / name)


def read_json(name):

    return json.loads(
        (TABLE_DIR / name).read_text(
            encoding="utf-8-sig"
        )
    )


def configure_style():

    plt.style.use("default")

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.labelsize": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "legend.fontsize": 10,
    })


def read_inputs():

    data = {
        "trials": read_csv(
            "advanced_policy_benchmark_trials.csv"
        ),
        "overall": read_csv(
            "advanced_policy_benchmark_overall.csv"
        ),
        "patterns": read_csv(
            "advanced_policy_benchmark_by_pattern.csv"
        ),
        "pareto": read_csv(
            "advanced_policy_tradeoff_pareto.csv"
        ),
        "budgets": read_csv(
            "advanced_policy_tradeoff_budgets.csv"
        ),
        "switches": read_csv(
            "advanced_policy_tradeoff_switches.csv"
        ),
        "bounds": read_csv(
            "advanced_policy_tradeoff_bounds.csv"
        ),
        "outcomes": read_csv(
            "advanced_policy_tradeoff_outcomes.csv"
        ),
        "benchmark_summary": read_json(
            "advanced_policy_benchmark_summary.json"
        ),
        "tradeoff_summary": read_json(
            "advanced_policy_tradeoff_summary.json"
        ),
    }

    return data


def validate_inputs(data):

    expected_counts = {
        "trials": 3200,
        "overall": 8,
        "patterns": 32,
        "pareto": 35,
        "budgets": 60,
        "switches": 8,
        "bounds": 8,
        "outcomes": 8,
    }

    for name, expected in expected_counts.items():

        require(
            len(data[name]) == expected,
            f"Unexpected record count: {name}",
        )

    require(
        data["benchmark_summary"]["benchmark_passed"]
        is True,
        "Benchmark validation failed.",
    )

    require(
        data["tradeoff_summary"]["analysis_passed"]
        is True,
        "Trade-off analysis failed.",
    )

    for name in (
        "benchmark_summary",
        "tradeoff_summary",
    ):

        require(
            data[name]["simulation_only"] is True,
            "Expected simulation-only data.",
        )

        require(
            data[name]["validation_failures"] == 0,
            "Validation failures detected.",
        )

    overall = data["overall"]
    trials = data["trials"]
    bounds = data["bounds"]
    budgets = data["budgets"]
    switches = data["switches"]

    require(
        not trials.duplicated([
            "pattern",
            "trial_id",
            "policy_id",
        ]).any(),
        "Duplicate trial records.",
    )

    require(
        (
            overall["total_switches"]
            == overall["voluntary_switches"]
            + overall["forced_switches"]
        ).all(),
        "Switch accounting mismatch.",
    )

    require(
        (
            overall["wins"]
            + overall["ties"]
            + overall["losses"]
            == overall["trials"]
        ).all(),
        "Invalid outcome counts.",
    )

    require(
        (
            switches["voluntary_switches_saved"]
            - switches["additional_forced_switches"]
            == switches["net_switches_saved"]
        ).all(),
        "Invalid switch decomposition.",
    )

    require(
        (
            bounds["observed_maximum_step_gap_percent"]
            <= bounds["theoretical_bound_percent"] + TOL
        ).all(),
        "Theoretical bound exceeded.",
    )

    require(
        (
            budgets["objective_gap_percent"]
            <= budgets["budget_percent"] + TOL
        ).all(),
        "Budget constraint violated.",
    )

    for _, row in overall.iterrows():

        group = trials[
            trials["policy_id"] == row["policy_id"]
        ]

        require(
            len(group) == 400,
            "Unexpected trials per policy.",
        )

        require(
            group["total_switches"].sum()
            == row["total_switches"],
            "Trial switch totals mismatch.",
        )

        require(
            np.isclose(
                group["total_objective_gap"].sum(),
                row["total_objective_gap"],
                atol=TOL,
                rtol=1e-9,
            ),
            "Objective gap mismatch.",
        )

    print("Source validation: PASSED")


def unique_policies(table):

    return (
        table[
            table["policy_id"] != "threshold_0pct"
        ]
        .sort_values("threshold")
        .reset_index(drop=True)
    )


def policy_labels(table):

    return [
        "Always Best"
        if row["policy_id"] == "always_best"
        else f"{row['threshold'] * 100:g}%"

        for _, row in table.iterrows()
    ]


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


def plot_switch_reduction(data):

    table = unique_policies(
        data["overall"]
    )

    fig, ax = plt.subplots(figsize=(11, 6))

    bars = ax.bar(
        policy_labels(table),
        table["switch_reduction_percent"],
        color=BLUE,
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=4,
    )

    ax.set_title("Total Switch Reduction")
    ax.set_xlabel("Improvement Threshold")
    ax.set_ylabel("Switch Reduction (%)")
    ax.set_ylim(0, 50)

    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "01_switch_reduction.png",
    )


def plot_objective_gap(data):

    table = unique_policies(
        data["overall"]
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    x = table["threshold"] * 100

    ax.plot(
        x,
        table["pooled_relative_gap_percent"],
        marker="o",
        linewidth=2.5,
        color=BLUE,
        label="Pooled objective gap",
    )

    ax.plot(
        x,
        table["p95_trial_gap_percent"],
        marker="s",
        linewidth=2,
        color=ORANGE,
        label="95th percentile trial gap",
    )

    ax.set_title("Objective Gap Sensitivity")
    ax.set_xlabel("Improvement Threshold (%)")
    ax.set_ylabel("Relative Objective Gap (%)")

    ax.legend()
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "02_objective_gap.png",
    )


def plot_pareto(data):

    table = data["pareto"]

    table = table[
        table["scope"] == "overall"
    ].sort_values("objective_gap_percent")

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        table["objective_gap_percent"],
        table["switch_reduction_percent"],
        marker="o",
        linewidth=2,
        color=BLUE,
    )

    for _, row in table.iterrows():

        ax.annotate(
            f"{row['threshold'] * 100:g}%",
            (
                row["objective_gap_percent"],
                row["switch_reduction_percent"],
            ),
            xytext=(7, 5),
            textcoords="offset points",
        )

    ax.set_title("Pareto Front: Quality vs Stability")
    ax.set_xlabel("Pooled Objective Gap (%)")
    ax.set_ylabel("Switch Reduction (%)")

    ax.set_xlim(left=-0.04)
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "03_pareto_front.png",
    )


def plot_pattern_comparison(data):

    table = data["patterns"]

    fig, ax = plt.subplots(figsize=(11, 7))

    names = {
        "always_available":
            "Always available",

        "independent_availability":
            "Independent availability",

        "persistent_unavailability":
            "Persistent unavailability",

        "global_interruption":
            "Global interruption",
    }

    for pattern, name in names.items():

        group = unique_policies(
            table[table["pattern"] == pattern]
        )

        ax.plot(
            group["threshold"] * 100,
            group["switch_reduction_percent"],
            marker="o",
            linewidth=2,
            label=name,
        )

    ax.set_title("Switch Reduction by Availability Pattern")
    ax.set_xlabel("Improvement Threshold (%)")
    ax.set_ylabel("Switch Reduction (%)")

    ax.legend()
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "04_pattern_comparison.png",
    )


def plot_switch_accounting(data):

    table = unique_policies(
        data["overall"]
    )

    labels = policy_labels(table)

    voluntary = table["voluntary_switches"]
    forced = table["forced_switches"]

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.bar(
        labels,
        voluntary,
        label="Voluntary switches",
        color=BLUE,
    )

    ax.bar(
        labels,
        forced,
        bottom=voluntary,
        label="Forced switches",
        color=ORANGE,
    )

    for index, total in enumerate(
        table["total_switches"]
    ):

        ax.text(
            index,
            total + 65,
            f"{total:,}",
            ha="center",
        )

    ax.set_title("Voluntary and Forced Switches")
    ax.set_xlabel("Improvement Threshold")
    ax.set_ylabel("Total Switches")
    ax.set_ylim(0, 4500)

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "05_switch_accounting.png",
    )


def plot_outcomes(data):

    table = unique_policies(
        data["overall"]
    )

    labels = policy_labels(table)

    wins = table["wins"]
    ties = table["ties"]
    losses = table["losses"]

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.bar(
        labels,
        wins,
        color=GREEN,
        label="Fewer switches",
    )

    ax.bar(
        labels,
        ties,
        bottom=wins,
        color=GRAY,
        label="Equal switches",
    )

    ax.bar(
        labels,
        losses,
        bottom=wins + ties,
        color=RED,
        label="More switches",
    )

    ax.set_title("Paired Trial Outcomes")
    ax.set_xlabel("Improvement Threshold")
    ax.set_ylabel("Number of Trials")
    ax.set_ylim(0, 440)

    ax.legend(loc="upper center")
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "06_win_tie_loss.png",
    )


def plot_theoretical_bounds(data):

    table = unique_policies(
        data["bounds"]
    )

    x = table["threshold"] * 100

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        x,
        table["theoretical_bound_percent"],
        linestyle="--",
        linewidth=2.5,
        color=GRAY,
        label="Theoretical upper bound",
    )

    ax.scatter(
        x,
        table["observed_maximum_step_gap_percent"],
        s=65,
        color=BLUE,
        label="Observed maximum",
        zorder=3,
    )

    ax.set_title("Theoretical vs Observed Objective Gap")
    ax.set_xlabel("Improvement Threshold (%)")
    ax.set_ylabel("Maximum Step Gap (%)")

    ax.legend()
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "07_theoretical_bounds.png",
    )


def plot_budget_selection(data):

    table = data["budgets"]

    table = table[
        table["scope"] == "overall"
    ].sort_values("budget_percent")

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.step(
        table["budget_percent"],
        table["selected_threshold"] * 100,
        where="post",
        color=BLUE,
        linewidth=2.5,
    )

    ax.scatter(
        table["budget_percent"],
        table["selected_threshold"] * 100,
        color=BLUE,
        s=35,
    )

    ax.set_title("Policy Selection Under Objective Gap Budgets")
    ax.set_xlabel("Allowed Pooled Objective Gap (%)")
    ax.set_ylabel("Selected Improvement Threshold (%)")

    ax.set_yticks(
        [0, 1, 2.5, 5, 10, 15, 20]
    )

    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "08_budget_selection.png",
    )


def main():

    print("=" * 75)
    print("M3.2.5 - ADVANCED POLICY VISUALIZATION")
    print("=" * 75)

    configure_style()

    data = read_inputs()

    validate_inputs(data)

    print("Source trials:", len(data["trials"]))
    print("Pareto records:", len(data["pareto"]))
    print("Budget records:", len(data["budgets"]))

    paths = [
        plot_switch_reduction(data),
        plot_objective_gap(data),
        plot_pareto(data),
        plot_pattern_comparison(data),
        plot_switch_accounting(data),
        plot_outcomes(data),
        plot_theoretical_bounds(data),
        plot_budget_selection(data),
    ]

    require(
        len(paths) == 8 and len(set(paths)) == 8,
        "Unexpected figure count.",
    )

    records = []

    for path in paths:

        require(
            path.is_file()
            and path.stat().st_size > 0,
            f"Invalid figure: {path}",
        )

        image = plt.imread(path)

        require(
            image.ndim in (2, 3),
            "Unreadable figure.",
        )

        height, width = image.shape[:2]

        require(
            width > 0 and height > 0,
            "Invalid image dimensions.",
        )

        records.append({
            "filename": path.name,

            "size_bytes": path.stat().st_size,

            "width_pixels": int(width),

            "height_pixels": int(height),
        })

    summary = {
        "stage": "M3.2.5",

        "simulation_only": True,

        "number_of_figures": len(paths),

        "figure_dpi": DPI,

        "source_trials": len(data["trials"]),

        "source_pareto_records": len(data["pareto"]),

        "source_budget_records": len(data["budgets"]),

        "source_validation_passed": True,

        "image_readability_passed": True,

        "network_integration_tested": False,

        "statistical_significance_tested": False,

        "figures": records,

        "visualization_passed": True,
    }

    output = (
        TABLE_DIR
        / "advanced_policy_visualization_summary.json"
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
    print("=" * 75)

    print("Generated figures:", len(paths))
    print("Figure resolution:", DPI, "DPI")
    print("Source validation: PASSED")
    print("Image readability: PASSED")
    print("Output directory:", FIGURE_DIR)
    print("Saved:", output)

    print("\nAdvanced policy visualization: PASSED")


if __name__ == "__main__":
    main()