import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "reports" / "tables"
FIGURE_DIR = ROOT / "reports" / "figures" / "m3_4"

DPI = 300

SIZES = ["small", "medium", "large"]

POLICIES = {
    "always_best": "Always Best",
    "threshold_0pct": "Threshold 0%",
    "threshold_5pct": "Threshold 5%",
}

COLORS = {
    "always_best": "#2563EB",
    "threshold_0pct": "#64748B",
    "threshold_5pct": "#059669",
}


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
        "savefig.facecolor": "white",
    })


def read_inputs():

    return {
        "overall": read_csv(
            "system_performance_overall.csv"
        ),
        "trials": read_csv(
            "system_performance_trials.csv"
        ),
        "timings": read_csv(
            "system_performance_timings.csv"
        ),
        "paired": read_csv(
            "system_analysis_paired.csv"
        ),
        "comparisons": read_csv(
            "system_analysis_comparisons.csv"
        ),
        "scalability": read_csv(
            "system_analysis_scalability.csv"
        ),
        "quality": read_csv(
            "system_analysis_quality.csv"
        ),
        "benchmark": read_json(
            "system_performance_summary.json"
        ),
        "analysis": read_json(
            "system_analysis_summary.json"
        ),
    }


def validate_inputs(data):

    expected = {
        "overall": 9,
        "trials": 90,
        "timings": 450,
        "paired": 60,
        "comparisons": 6,
        "scalability": 9,
        "quality": 3,
    }

    for name, count in expected.items():

        require(
            len(data[name]) == count,
            f"Unexpected record count: {name}",
        )

    require(
        data["benchmark"]["benchmark_passed"] is True,
        "Benchmark did not pass.",
    )

    require(
        data["analysis"]["analysis_passed"] is True,
        "Analysis did not pass.",
    )

    for name in ("benchmark", "analysis"):

        require(
            data[name]["simulation_only"] is True,
            "Expected simulation-only data.",
        )

        require(
            data[name]["validation_failures"] == 0,
            "Source validation failed.",
        )

    overall = data["overall"]
    comparisons = data["comparisons"]
    quality = data["quality"]

    require(
        not overall.duplicated(
            ["size", "policy_id"]
        ).any(),
        "Duplicate performance summaries.",
    )

    require(
        set(overall["size"]) == set(SIZES),
        "Invalid problem sizes.",
    )

    require(
        set(overall["policy_id"]) == set(POLICIES),
        "Invalid policy identifiers.",
    )

    for column in (
        "mean_runtime_ms",
        "mean_peak_python_memory_kib",
        "mean_decisions_per_second",
    ):

        require(
            np.isfinite(overall[column]).all()
            and (overall[column] > 0).all(),
            f"Invalid metric: {column}",
        )

    require(
        (
            comparisons["faster_trials"]
            + comparisons["slower_trials"]
            + comparisons["equal_runtime_trials"]
            == comparisons["paired_trials"]
        ).all(),
        "Runtime accounting mismatch.",
    )

    require(
        (
            comparisons["fewer_switch_trials"]
            + comparisons["equal_switch_trials"]
            + comparisons["more_switch_trials"]
            == comparisons["paired_trials"]
        ).all(),
        "Switch accounting mismatch.",
    )

    selected = quality[
        quality["policy_id"] == "threshold_5pct"
    ].iloc[0]

    require(
        int(selected["switches_saved"]) == 362,
        "Unexpected saved-switch count.",
    )

    require(
        np.isclose(
            selected["pooled_relative_gap_percent"],
            data["analysis"]["threshold_5pct"][
                "pooled_relative_gap_percent"
            ],
            atol=1e-9,
        ),
        "Objective gap mismatch.",
    )

    print("Source validation: PASSED")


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


def grouped_metric(
    data,
    column,
    title,
    ylabel,
    filename,
    log_scale=False,
):

    table = data["overall"]

    fig, ax = plt.subplots(figsize=(11, 6))

    x = np.arange(len(SIZES))
    width = 0.24

    for index, (policy, label) in enumerate(
        POLICIES.items()
    ):

        group = (
            table[table["policy_id"] == policy]
            .set_index("size")
            .loc[SIZES]
        )

        bars = ax.bar(
            x + (index - 1) * width,
            group[column],
            width=width,
            color=COLORS[policy],
            label=label,
        )

        ax.bar_label(
            bars,
            fmt="%.2f",
            fontsize=8,
            padding=4,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(
        [size.capitalize() for size in SIZES]
    )

    if log_scale:
        ax.set_yscale("log")
        ax.set_ylim(
            table[column].min() * 0.6,
            table[column].max() * 2.2,
        )
    else:
        ax.set_ylim(0, table[column].max() * 1.25)

    ax.set_title(title)
    ax.set_xlabel("Problem Size")
    ax.set_ylabel(ylabel)

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(fig, filename)


def plot_scalability(data):

    table = data["scalability"]

    fig, ax = plt.subplots(figsize=(11, 7))

    for policy, label in POLICIES.items():

        group = (
            table[table["policy_id"] == policy]
            .set_index("size")
            .loc[SIZES]
        )

        ax.plot(
            group["candidate_step_pairs"],
            group["mean_runtime_ms"],
            marker="o",
            linewidth=2,
            color=COLORS[policy],
            label=label,
        )

    ax.set_xscale("log")
    ax.set_yscale("log")

    ax.set_title("Runtime Scalability")
    ax.set_xlabel("Candidate-Step Pairs (log scale)")
    ax.set_ylabel("Mean Runtime (ms, log scale)")

    ax.legend()
    ax.grid(alpha=0.2, which="both")

    return save_figure(
        fig,
        "04_scalability.png",
    )


def plot_paired_runtime(data):

    table = data["paired"]

    fig, ax = plt.subplots(figsize=(11, 6))

    values = [
        table[
            (table["size"] == size)
            & (
                table["policy_id"]
                == "threshold_5pct"
            )
        ]["runtime_change_percent"].to_numpy()

        for size in SIZES
    ]

    ax.boxplot(
        values,
        patch_artist=True,
        boxprops={"facecolor": "#BFDBFE"},
        medianprops={
            "color": "#1D4ED8",
            "linewidth": 2,
        },
    )

    ax.set_xticks([1, 2, 3])

    ax.set_xticklabels(
        [size.capitalize() for size in SIZES]
    )

    ax.axhline(
        0,
        linestyle="--",
        color="#64748B",
    )

    ax.set_title("Paired Runtime Changes: Threshold 5%")
    ax.set_xlabel("Problem Size")
    ax.set_ylabel("Runtime Change (%)")

    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "05_paired_runtime.png",
    )


def threshold_five_table(data):

    table = data["comparisons"]

    return (
        table[
            table["policy_id"] == "threshold_5pct"
        ]
        .set_index("size")
        .loc[SIZES]
    )


def plot_switch_reduction(data):

    table = threshold_five_table(data)

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        [size.capitalize() for size in SIZES],
        table["switch_reduction_percent"],
        color="#059669",
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=5,
    )

    ax.set_ylim(
        0,
        table["switch_reduction_percent"].max() * 1.25,
    )

    ax.set_title("Switch Reduction: Threshold 5%")
    ax.set_xlabel("Problem Size")
    ax.set_ylabel("Switch Reduction (%)")

    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "06_switch_reduction.png",
    )


def plot_objective_gap(data):

    table = threshold_five_table(data)

    fig, ax = plt.subplots(figsize=(11, 6))

    x = np.arange(len(SIZES))

    pooled = ax.bar(
        x - 0.18,
        table["pooled_relative_gap_percent"],
        width=0.36,
        color="#2563EB",
        label="Pooled relative gap",
    )

    maximum = ax.bar(
        x + 0.18,
        table["maximum_trial_gap_percent"],
        width=0.36,
        color="#D97706",
        label="Maximum trial gap",
    )

    ax.bar_label(
        pooled,
        fmt="%.4f%%",
        fontsize=9,
        padding=4,
    )

    ax.bar_label(
        maximum,
        fmt="%.4f%%",
        fontsize=9,
        padding=4,
    )

    ax.set_xticks(x)

    ax.set_xticklabels(
        [size.capitalize() for size in SIZES]
    )

    ax.set_ylim(
        0,
        table["maximum_trial_gap_percent"].max() * 1.3,
    )

    ax.set_title("Relative Objective Gap: Threshold 5%")
    ax.set_xlabel("Problem Size")
    ax.set_ylabel("Objective Gap (%)")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "07_objective_gap.png",
    )


def plot_policy_outcomes(data):

    table = threshold_five_table(data)

    fig, ax = plt.subplots(figsize=(11, 6))

    labels = [
        size.capitalize()
        for size in SIZES
    ]

    fewer = table["fewer_switch_trials"]
    equal = table["equal_switch_trials"]
    more = table["more_switch_trials"]

    ax.bar(
        labels,
        fewer,
        label="Fewer switches",
        color="#059669",
    )

    ax.bar(
        labels,
        equal,
        bottom=fewer,
        label="Equal switches",
        color="#64748B",
    )

    ax.bar(
        labels,
        more,
        bottom=fewer + equal,
        label="More switches",
        color="#DC2626",
    )

    for i in range(len(SIZES)):

        if fewer.iloc[i] > 0:
            ax.text(
                i,
                fewer.iloc[i] / 2,
                str(fewer.iloc[i]),
                color="white",
                ha="center",
                va="center",
            )

        if equal.iloc[i] > 0:
            ax.text(
                i,
                fewer.iloc[i] + equal.iloc[i] / 2,
                str(equal.iloc[i]),
                color="white",
                ha="center",
                va="center",
            )

    ax.set_ylim(0, 12)

    ax.set_title("Paired Switch Outcomes: Threshold 5%")
    ax.set_xlabel("Problem Size")
    ax.set_ylabel("Number of Trials")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "08_policy_outcomes.png",
    )


def main():

    print("=" * 75)
    print("M3.4.5 - SYSTEM PERFORMANCE VISUALIZATION")
    print("=" * 75)

    configure_style()

    data = read_inputs()

    validate_inputs(data)

    paths = [
        grouped_metric(
            data,
            "mean_runtime_ms",
            "Policy Runtime Comparison",
            "Mean Runtime (ms, log scale)",
            "01_runtime_comparison.png",
            log_scale=True,
        ),

        grouped_metric(
            data,
            "mean_peak_python_memory_kib",
            "Peak Python Memory Comparison",
            "Mean Peak Allocation (KiB, log scale)",
            "02_memory_comparison.png",
            log_scale=True,
        ),

        grouped_metric(
            data,
            "mean_decisions_per_second",
            "Decision Processing Throughput",
            "Decisions per Second",
            "03_throughput_comparison.png",
        ),

        plot_scalability(data),
        plot_paired_runtime(data),
        plot_switch_reduction(data),
        plot_objective_gap(data),
        plot_policy_outcomes(data),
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
            height > 0 and width > 0,
            "Invalid image dimensions.",
        )

        records.append({
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "width_pixels": int(width),
            "height_pixels": int(height),
        })

    summary = {
        "stage": "M3.4.5",
        "simulation_only": True,

        "number_of_figures": len(paths),
        "figure_dpi": DPI,

        "source_policy_trials":
            len(data["trials"]),

        "source_timing_records":
            len(data["timings"]),

        "source_paired_comparisons":
            len(data["paired"]),

        "source_validation_passed": True,
        "image_readability_passed": True,

        "memory_method": "tracemalloc",

        "network_integration_tested": False,
        "vehicle_movement_simulated": False,
        "statistical_significance_tested": False,

        "figures": records,

        "visualization_passed": True,
    }

    output = (
        TABLE_DIR
        / "system_visualization_summary.json"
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

    print("\nSystem performance visualization: PASSED")


if __name__ == "__main__":
    main()