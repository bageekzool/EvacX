import json
import math

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = PROJECT_ROOT / "reports" / "tables"

FIGURE_DIR = (
    PROJECT_ROOT / "reports" / "figures" / "m2_3"
)

DPI = 300

POLICY_ORDER = [
    "always_best",
    "threshold_0",
    "threshold_1",
    "threshold_2.5",
    "threshold_5",
    "threshold_10",
    "threshold_15",
    "threshold_20",
]

PATTERN_ORDER = [
    "stable",
    "gradual",
    "fluctuating",
    "abrupt",
]

PATTERN_COLORS = {
    "stable": "#2563EB",
    "gradual": "#059669",
    "fluctuating": "#DC2626",
    "abrupt": "#D97706",
}

PRIMARY_COLOR = "#2563EB"

SECONDARY_COLOR = "#64748B"

GREEN = "#059669"

RED = "#DC2626"


def configure_style():

    plt.style.use("default")

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.labelsize": 12,
        "axes.titleweight": "bold",
        "legend.fontsize": 10,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.facecolor": "white",
    })


def read_results():

    overall = pd.read_csv(
        TABLE_DIR / "policy_sensitivity_overall.csv"
    )

    patterns = pd.read_csv(
        TABLE_DIR / "policy_sensitivity_by_pattern.csv"
    )

    trials = pd.read_csv(
        TABLE_DIR / "policy_sensitivity_trials.csv"
    )

    with (
        TABLE_DIR / "policy_sensitivity_summary.json"
    ).open("r", encoding="utf-8") as file:

        summary = json.load(file)

    if not summary["benchmark_passed"]:
        raise ValueError("Benchmark did not pass.")

    if summary.get("simulation_only") is not True:
        raise ValueError("Expected simulation results.")

    if not summary["all_validation_checks_passed"]:
        raise ValueError("Validation checks failed.")

    assert len(overall) == 8
    assert len(patterns) == 32
    assert len(trials) == 3200

    assert set(overall["policy_id"]) == set(POLICY_ORDER)

    assert set(patterns["pattern"]) == set(PATTERN_ORDER)

    assert not overall.duplicated("policy_id").any()

    assert not patterns.duplicated(
        ["pattern", "policy_id"]
    ).any()

    assert not trials.duplicated(
        ["pattern", "trial_id", "policy_id"]
    ).any()

    assert (
        trials["validation_passed"]
        .astype(str)
        .str.lower()
        .eq("true")
        .all()
    )

    for policy_id in POLICY_ORDER:

        group = trials[
            trials["policy_id"] == policy_id
        ]

        row = overall[
            overall["policy_id"] == policy_id
        ].iloc[0]

        assert len(group) == 400

        assert int(
            group["solution_changes"].sum()
        ) == int(
            row["total_solution_changes"]
        )

        assert math.isclose(
            group["objective_gap"].sum(),
            row["total_objective_gap"],
            rel_tol=1e-9,
            abs_tol=1e-8,
        )

        assert (
            group["relative_gap_percent"] >= -1e-8
        ).all()

    overall = (
        overall
        .set_index("policy_id")
        .loc[POLICY_ORDER]
        .reset_index()
    )

    return overall, patterns, trials, summary


def threshold_results(overall):

    return (
        overall[
            overall["policy_id"] != "always_best"
        ]
        .sort_values("threshold")
        .copy()
    )


def threshold_labels(data):

    return [
        f"{value * 100:g}%"
        for value in data["threshold"]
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


def plot_switch_reduction(overall):

    data = threshold_results(overall)

    labels = threshold_labels(data)

    values = data["switch_reduction_percent"]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    bars = ax.bar(
        labels,
        values,
        color=PRIMARY_COLOR,
        width=0.65,
    )

    ax.bar_label(
        bars,
        labels=[
            f"{value:.1f}%"
            for value in values
        ],
        padding=4,
    )

    ax.set_title(
        "Solution Switch Reduction"
    )

    ax.set_xlabel(
        "Improvement Threshold"
    )

    ax.set_ylabel(
        "Switch Reduction (%)"
    )

    ax.set_ylim(
        0,
        max(values) * 1.18,
    )

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "01_switch_reduction.png",
    )


def plot_objective_gap(overall):

    data = threshold_results(overall)

    x = data["threshold"] * 100

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    ax.plot(
        x,
        data["pooled_relative_gap_percent"],
        color=PRIMARY_COLOR,
        marker="o",
        linewidth=2,
        label="Pooled relative gap",
    )

    ax.plot(
        x,
        data["mean_trial_gap_percent"],
        color=GREEN,
        marker="s",
        linestyle="--",
        linewidth=2,
        label="Mean trial gap",
    )

    ax.plot(
        x,
        data["p95_trial_gap_percent"],
        color=RED,
        marker="^",
        linewidth=2,
        label="95th percentile trial gap",
    )

    ax.set_title(
        "Objective Quality vs Improvement Threshold"
    )

    ax.set_xlabel(
        "Improvement Threshold (%)"
    )

    ax.set_ylabel(
        "Relative Objective Gap (%)"
    )

    ax.set_xticks(x)

    ax.legend()

    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "02_objective_gap.png",
    )


def plot_pareto_front(overall, summary):

    data = threshold_results(overall)

    data = data.sort_values(
        "total_solution_changes"
    )

    pareto_ids = set(
        summary["pareto_front"]
    )

    front = data[
        data["policy_id"].isin(pareto_ids)
    ]

    dominated = data[
        ~data["policy_id"].isin(pareto_ids)
    ]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    if not front.empty:

        ax.plot(
            front["total_solution_changes"],
            front["pooled_relative_gap_percent"],
            color=PRIMARY_COLOR,
            linestyle="--",
            linewidth=1.5,
            alpha=0.8,
        )

        ax.scatter(
            front["total_solution_changes"],
            front["pooled_relative_gap_percent"],
            color=PRIMARY_COLOR,
            s=75,
            label="Non-dominated settings",
            zorder=3,
        )

    if not dominated.empty:

        ax.scatter(
            dominated["total_solution_changes"],
            dominated["pooled_relative_gap_percent"],
            color=SECONDARY_COLOR,
            s=65,
            label="Dominated settings",
            zorder=3,
        )

    for _, row in data.iterrows():

        label = f"{row['threshold'] * 100:g}%"

        if row["threshold"] == 0:
            label = "0% / Always Best"

        offset = (
            (-8, 10)
            if row["threshold"] == 0
            else (6, 9)
        )

        alignment = (
            "right"
            if row["threshold"] == 0
            else "left"
        )

        ax.annotate(
            label,
            (
                row["total_solution_changes"],
                row["pooled_relative_gap_percent"],
            ),
            xytext=offset,
            textcoords="offset points",
            ha=alignment,
            fontsize=10,
        )

    ax.set_title(
        "Pareto Front: Stability vs Objective Quality"
    )

    ax.set_xlabel(
        "Total Solution Switches"
    )

    ax.set_ylabel(
        "Pooled Relative Objective Gap (%)"
    )

    ax.margins(
        x=0.12,
        y=0.15,
    )

    ax.legend()

    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "03_pareto_front.png",
    )


def plot_pattern_comparison(patterns):

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(15, 6),
    )

    for pattern in PATTERN_ORDER:

        data = patterns[
            (patterns["pattern"] == pattern)
            & (
                patterns["policy_id"]
                != "always_best"
            )
        ].sort_values("threshold")

        x = data["threshold"] * 100

        axes[0].plot(
            x,
            data["switch_reduction_percent"],
            color=PATTERN_COLORS[pattern],
            marker="o",
            linewidth=2,
            label=pattern.capitalize(),
        )

        axes[1].plot(
            x,
            data["pooled_relative_gap_percent"],
            color=PATTERN_COLORS[pattern],
            marker="o",
            linewidth=2,
            label=pattern.capitalize(),
        )

    axes[0].set_title(
        "Switch Reduction by Pattern"
    )

    axes[0].set_ylabel(
        "Switch Reduction (%)"
    )

    axes[0].set_ylim(
        0,
        108,
    )

    axes[1].set_title(
        "Objective Gap by Pattern"
    )

    axes[1].set_ylabel(
        "Pooled Relative Gap (%)"
    )

    for ax in axes:

        ax.set_xlabel(
            "Improvement Threshold (%)"
        )

        ax.set_xticks(
            [0, 1, 2.5, 5, 10, 15, 20]
        )

        ax.legend()

        ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "04_pattern_comparison.png",
    )


def plot_gap_distribution(trials):

    ids = POLICY_ORDER[1:]

    labels = [
        "0%",
        "1%",
        "2.5%",
        "5%",
        "10%",
        "15%",
        "20%",
    ]

    values = [
        trials.loc[
            trials["policy_id"] == policy_id,
            "relative_gap_percent",
        ].to_numpy()
        for policy_id in ids
    ]

    fig, ax = plt.subplots(
        figsize=(11, 6),
    )

    boxplot = ax.boxplot(
        values,
        patch_artist=True,
        showfliers=True,
        showmeans=True,
        meanprops={
            "marker": "D",
            "markerfacecolor": GREEN,
            "markeredgecolor": GREEN,
            "markersize": 5,
        },
        medianprops={
            "color": "#111827",
            "linewidth": 1.6,
        },
        flierprops={
            "marker": "o",
            "markersize": 3,
            "alpha": 0.35,
        },
    )

    for patch in boxplot["boxes"]:

        patch.set_facecolor(
            PRIMARY_COLOR
        )

        patch.set_alpha(0.45)

    ax.set_xticks(
        range(1, len(labels) + 1)
    )

    ax.set_xticklabels(labels)

    ax.set_title(
        "Distribution of Trial Objective Gaps"
    )

    ax.set_xlabel(
        "Improvement Threshold"
    )

    ax.set_ylabel(
        "Trial Relative Gap (%)"
    )

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "05_gap_distribution.png",
    )


def plot_win_tie_loss(overall):

    data = threshold_results(overall)

    labels = threshold_labels(data)

    wins = data["wins"].to_numpy()

    ties = data["ties"].to_numpy()

    losses = data["losses"].to_numpy()

    fig, ax = plt.subplots(
        figsize=(10, 6),
    )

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
        color=SECONDARY_COLOR,
        label="Equal switches",
    )

    ax.bar(
        labels,
        losses,
        bottom=wins + ties,
        color=RED,
        label="More switches",
    )

    for i in range(len(labels)):

        if wins[i] > 0:

            ax.text(
                i,
                wins[i] / 2,
                str(wins[i]),
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
            )

        if ties[i] > 0:

            ax.text(
                i,
                wins[i] + ties[i] / 2,
                str(ties[i]),
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
            )

    ax.set_title(
        "Switch Count Comparison Across Trials"
    )

    ax.set_xlabel(
        "Improvement Threshold"
    )

    ax.set_ylabel(
        "Number of Trials"
    )

    ax.set_ylim(
        0,
        455,
    )

    ax.legend(
        loc="upper center",
        ncol=3,
    )

    return save_figure(
        fig,
        "06_win_tie_loss.png",
    )


def plot_runtime_comparison(overall):

    labels = [
        "Always Best",
        "0%",
        "1%",
        "2.5%",
        "5%",
        "10%",
        "15%",
        "20%",
    ]

    positions = np.arange(
        len(labels)
    )

    width = 0.36

    fig, ax = plt.subplots(
        figsize=(12, 6),
    )

    ax.bar(
        positions - width / 2,
        overall["mean_runtime_ms"],
        width,
        color=PRIMARY_COLOR,
        label="Mean runtime",
    )

    ax.bar(
        positions + width / 2,
        overall["median_runtime_ms"],
        width,
        color=SECONDARY_COLOR,
        label="Median runtime",
    )

    ax.set_xticks(positions)

    ax.set_xticklabels(
        labels,
        rotation=20,
    )

    ax.set_title(
        "Temporal Policy Runtime Comparison"
    )

    ax.set_xlabel(
        "Policy Configuration"
    )

    ax.set_ylabel(
        "Runtime per 50-Step Trial (ms)"
    )

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "07_runtime_comparison.png",
    )


def plot_theoretical_gap_bound(overall):

    data = threshold_results(overall)

    theta = data["threshold"].to_numpy()

    if np.any(theta >= 1):

        raise ValueError(
            "Theoretical bound requires threshold < 1."
        )

    theoretical = (
        theta / (1 - theta)
    ) * 100

    observed = data[
        "maximum_step_gap_percent"
    ].to_numpy()

    assert np.all(
        observed <= theoretical + 1e-6
    )

    fig, ax = plt.subplots(
        figsize=(10, 6),
    )

    ax.plot(
        theta * 100,
        theoretical,
        color=RED,
        marker="o",
        linestyle="--",
        linewidth=2.2,
        label="Theoretical upper bound",
    )

    ax.scatter(
        theta * 100,
        observed,
        color=PRIMARY_COLOR,
        marker="x",
        s=85,
        linewidths=2,
        label="Observed maximum",
        zorder=4,
    )

    ax.set_title(
        "Theoretical and Observed Objective Gap"
    )

    ax.set_xlabel(
        "Improvement Threshold (%)"
    )

    ax.set_ylabel(
        "Maximum Step Gap (%)"
    )

    ax.set_xticks(theta * 100)

    ax.legend()

    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "08_theoretical_gap_bound.png",
    )


def main():

    print("=" * 75)

    print(
        "POLICY SENSITIVITY SCIENTIFIC VISUALIZATION"
    )

    print("=" * 75)

    configure_style()

    overall, patterns, trials, summary = (
        read_results()
    )

    print("Overall rows:", len(overall))

    print("Pattern rows:", len(patterns))

    print("Trial rows:", len(trials))

    print("Source validation: PASSED")

    print("Output directory:", FIGURE_DIR)

    print("\nGenerating figures...\n")

    paths = [
        plot_switch_reduction(overall),

        plot_objective_gap(overall),

        plot_pareto_front(
            overall,
            summary,
        ),

        plot_pattern_comparison(
            patterns
        ),

        plot_gap_distribution(
            trials
        ),

        plot_win_tie_loss(
            overall
        ),

        plot_runtime_comparison(
            overall
        ),

        plot_theoretical_gap_bound(
            overall
        ),
    ]

    assert len(paths) == 8

    assert len(set(paths)) == 8

    for path in paths:

        assert path.is_file()

        assert path.stat().st_size > 0

        image = plt.imread(path)

        assert image.ndim in (2, 3)

        assert image.shape[0] > 0

        assert image.shape[1] > 0

    print("\nFINAL VALIDATION")

    print("-" * 75)

    print("Generated figures:", len(paths))

    print("Figure resolution:", DPI, "DPI")

    print("Source validation: PASSED")

    print("Image readability: PASSED")

    print("Theoretical bound: PASSED")

    print(
        "\nPolicy visualization: PASSED"
    )


if __name__ == "__main__":

    main()