import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TABLE_DIR = ROOT / "reports" / "tables"
FIGURE_DIR = ROOT / "reports" / "figures" / "m3_3"

DPI = 300

BLUE = "#2563EB"
GREEN = "#059669"
ORANGE = "#D97706"
GRAY = "#64748B"

PATTERNS = {
    "independent": "Independent",
    "positive_correlation": "Positive correlation",
    "convex_tradeoff": "Convex trade-off",
    "concave_tradeoff": "Concave trade-off",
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
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })


def read_inputs():

    return {
        "overall": read_csv(
            "weight_benchmark_overall.csv"
        ),
        "patterns": read_csv(
            "weight_benchmark_by_pattern.csv"
        ),
        "trials": read_csv(
            "weight_benchmark_trials.csv"
        ),
        "evaluations": read_csv(
            "weight_benchmark_evaluations.csv"
        ),
        "classification": read_csv(
            "weight_tradeoff_by_pattern.csv"
        ),
        "intervals": read_csv(
            "weight_tradeoff_intervals.csv"
        ),
        "tradeoff_overall": read_csv(
            "weight_tradeoff_overall.csv"
        ),
        "defaults": read_csv(
            "weight_tradeoff_default_weights.csv"
        ),
        "benchmark_summary": read_json(
            "weight_benchmark_summary.json"
        ),
        "tradeoff_summary": read_json(
            "weight_tradeoff_summary.json"
        ),
    }


def validate_inputs(data):

    expected_counts = {
        "overall": 3,
        "patterns": 12,
        "trials": 1200,
        "evaluations": 53200,
        "classification": 4,
        "intervals": 4576,
        "tradeoff_overall": 1,
        "defaults": 4,
    }

    for name, expected in expected_counts.items():

        require(
            len(data[name]) == expected,
            f"Unexpected record count: {name}",
        )

    require(
        data["benchmark_summary"]["benchmark_passed"]
        is True,
        "Benchmark failed.",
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
            "Expected simulation-only results.",
        )

        require(
            data[name]["validation_failures"] == 0,
            "Source validation failures.",
        )

    overall = data["overall"].sort_values(
        "grid_size"
    )

    classification = data["classification"]

    intervals = data["intervals"]

    require(
        not intervals.duplicated([
            "pattern",
            "trial_id",
            "seed",
            "solution_id",
        ]).any(),
        "Duplicate Pareto records.",
    )

    require(
        set(classification["pattern"]) == set(PATTERNS),
        "Unexpected pattern names.",
    )

    require(
        (
            classification["discovered_grid_101"]
            + classification["resolution_limited_points"]
            + classification["unsupported_points"]
            == classification["pareto_points"]
        ).all(),
        "Classification accounting mismatch.",
    )

    require(
        (
            classification["discovered_grid_101"]
            + classification["resolution_limited_points"]
            == classification["supported_points"]
        ).all(),
        "Supported-point accounting mismatch.",
    )

    require(
        classification["pareto_points"].sum() == 4576,
        "Invalid Pareto total.",
    )

    coverage = overall[
        "pooled_coverage_percent"
    ].to_numpy(dtype=float)

    require(
        np.isfinite(coverage).all()
        and (coverage >= 0).all()
        and (coverage <= 100).all(),
        "Invalid coverage values.",
    )

    require(
        (np.diff(coverage) >= -1e-9).all(),
        "Nested coverage mismatch.",
    )

    for _, row in overall.iterrows():

        size = int(row["grid_size"])

        column = f"covered_grid_{size}"

        discovered = (
            intervals[column]
            .astype(str)
            .str.lower()
            .eq("true")
            .sum()
        )

        require(
            discovered
            == row["total_pareto_points_found"],
            "Coverage total mismatch.",
        )

    expected_categories = {
        "discovered": 2525,
        "grid_resolution_limitation": 152,
        "unsupported_pareto_solution": 1899,
    }

    actual_categories = (
        intervals["classification"]
        .value_counts()
        .to_dict()
    )

    require(
        actual_categories == expected_categories,
        "Classification totals mismatch.",
    )

    require(
        data["defaults"][
            "pareto_efficient_selections"
        ].sum() == 400,
        "Default weight verification failed.",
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


def plot_grid_coverage(data):

    table = data["overall"].sort_values(
        "grid_size"
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        table["grid_size"].astype(str),
        table["pooled_coverage_percent"],
        color=BLUE,
    )

    ax.bar_label(
        bars,
        fmt="%.2f%%",
        padding=5,
    )

    limit = data["tradeoff_overall"].iloc[0][
        "maximum_weighted_sum_coverage_percent"
    ]

    ax.axhline(
        limit,
        linestyle="--",
        color=ORANGE,
        label=f"Analytical limit: {limit:.2f}%",
    )

    ax.set_title("Pareto Coverage by Weight Grid Size")
    ax.set_xlabel("Number of Weight Combinations")
    ax.set_ylabel("Pooled Coverage (%)")

    ax.set_ylim(0, 100)
    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "01_grid_coverage.png",
    )


def plot_pattern_coverage(data):

    table = data["patterns"]

    fig, ax = plt.subplots(figsize=(12, 7))

    x = np.arange(len(PATTERNS))
    width = 0.24

    for index, size in enumerate((11, 21, 101)):

        group = (
            table[table["grid_size"] == size]
            .set_index("pattern")
            .loc[list(PATTERNS)]
        )

        bars = ax.bar(
            x + (index - 1) * width,
            group["pooled_coverage_percent"],
            width=width,
            label=f"{size} weights",
        )

        ax.bar_label(
            bars,
            fmt="%.1f",
            fontsize=8,
            padding=3,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(
        PATTERNS.values(),
        rotation=10,
    )

    ax.set_ylim(0, 115)

    ax.set_title("Coverage by Problem Pattern")
    ax.set_ylabel("Pareto Coverage (%)")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "02_pattern_coverage.png",
    )


def plot_classification(data):

    table = (
        data["classification"]
        .set_index("pattern")
        .loc[list(PATTERNS)]
    )

    labels = list(PATTERNS.values())

    discovered = table["discovered_grid_101"]
    limited = table["resolution_limited_points"]
    unsupported = table["unsupported_points"]

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.barh(
        labels,
        discovered,
        color=BLUE,
        label="Discovered",
    )

    ax.barh(
        labels,
        limited,
        left=discovered,
        color=ORANGE,
        label="Resolution limited",
    )

    ax.barh(
        labels,
        unsupported,
        left=discovered + limited,
        color=GRAY,
        label="Unsupported",
    )

    ax.set_title("Pareto Point Classification")
    ax.set_xlabel("Number of Pareto Points")

    ax.invert_yaxis()
    ax.legend()
    ax.grid(axis="x", alpha=0.2)

    return save_figure(
        fig,
        "03_pareto_classification.png",
    )


def plot_coverage_limits(data):

    table = (
        data["classification"]
        .set_index("pattern")
        .loc[list(PATTERNS)]
    )

    x = np.arange(len(PATTERNS))

    fig, ax = plt.subplots(figsize=(11, 6))

    actual = ax.bar(
        x - 0.18,
        table["actual_grid_101_coverage_percent"],
        width=0.36,
        color=BLUE,
        label="Actual coverage",
    )

    maximum = ax.bar(
        x + 0.18,
        table[
            "maximum_weighted_sum_coverage_percent"
        ],
        width=0.36,
        color=GREEN,
        label="Analytical maximum",
    )

    ax.bar_label(
        actual,
        fmt="%.1f%%",
        fontsize=9,
        padding=3,
    )

    ax.bar_label(
        maximum,
        fmt="%.1f%%",
        fontsize=9,
        padding=3,
    )

    ax.set_xticks(x)

    ax.set_xticklabels(
        PATTERNS.values(),
        rotation=10,
    )

    ax.set_ylim(0, 115)

    ax.set_title("Actual vs Analytical Coverage")
    ax.set_ylabel("Coverage (%)")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "04_coverage_limits.png",
    )


def plot_objective_sensitivity(data):

    evaluations = data["evaluations"]

    table = evaluations[
        evaluations["grid_size"] == 101
    ]

    group = (
        table.groupby(
            "distance_weight",
            as_index=False,
        )[[
            "distance_value",
            "risk_value",
        ]]
        .mean()
        .sort_values("distance_weight")
    )

    require(
        len(group) == 101,
        "Invalid sensitivity group count.",
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        group["distance_weight"],
        group["distance_value"],
        color=BLUE,
        linewidth=2.5,
        label="Mean objective D",
    )

    ax.plot(
        group["distance_weight"],
        group["risk_value"],
        color=ORANGE,
        linewidth=2.5,
        label="Mean objective R",
    )

    ax.axvline(
        0.4,
        linestyle="--",
        color=GRAY,
        label="Default weight (0.4)",
    )

    ax.set_title("Objective Sensitivity to Weights")

    ax.set_xlabel("Weight of Objective D")
    ax.set_ylabel("Mean Objective Component")

    ax.legend()
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "05_objective_sensitivity.png",
    )


def plot_weight_intervals(data):

    table = data["intervals"]

    # Fixed illustrative example, not selected
    # according to its coverage performance.
    group = table[
        (table["pattern"] == "convex_tradeoff")
        & (table["trial_id"] == 1)
    ].copy()

    group = group[
        group["supported_by_weighted_sum"]
        .astype(str)
        .str.lower()
        .eq("true")
    ]

    group = group.sort_values(
        "minimum_optimal_weight"
    ).reset_index(drop=True)

    require(
        len(group) == 20,
        "Invalid illustrative interval count.",
    )

    lower = group["minimum_optimal_weight"]
    upper = group["maximum_optimal_weight"]

    require(
        (lower >= 0).all()
        and (upper <= 1).all()
        and (upper >= lower).all(),
        "Invalid interval boundaries.",
    )

    fig, ax = plt.subplots(figsize=(11, 9))

    for index, row in group.iterrows():

        covered = (
            str(row["covered_grid_101"]).lower()
            == "true"
        )

        color = BLUE if covered else ORANGE

        ax.hlines(
            index,
            row["minimum_optimal_weight"],
            row["maximum_optimal_weight"],
            linewidth=4,
            color=color,
        )

        ax.scatter(
            [
                row["minimum_optimal_weight"],
                row["maximum_optimal_weight"],
            ],
            [index, index],
            color=color,
            s=16,
        )

    ax.set_yticks(np.arange(len(group)))

    ax.set_yticklabels(
        group["solution_id"]
    )

    ax.set_xlim(-0.02, 1.02)

    ax.set_title(
        "Optimal Weight Intervals\n"
        "Convex Trade-off - Trial 1"
    )

    ax.set_xlabel("Weight of Objective D")
    ax.set_ylabel("Candidate Solution")

    ax.plot(
        [], [],
        color=BLUE,
        linewidth=4,
        label="Covered by 101-weight grid",
    )

    ax.plot(
        [], [],
        color=ORANGE,
        linewidth=4,
        label="Resolution limited",
    )

    ax.legend()
    ax.grid(axis="x", alpha=0.2)

    return save_figure(
        fig,
        "06_weight_intervals.png",
    )


def plot_fully_covered_problems(data):

    table = data["overall"].sort_values(
        "grid_size"
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    full = table["fully_covered_problems"]

    partial = table["problems"] - full

    labels = table["grid_size"].astype(str)

    first = ax.bar(
        labels,
        full,
        color=GREEN,
        label="Fully covered",
    )

    second = ax.bar(
        labels,
        partial,
        bottom=full,
        color=GRAY,
        label="Partially covered",
    )

    ax.bar_label(
        first,
        label_type="center",
        color="white",
        fontweight="bold",
    )

    ax.bar_label(
        second,
        label_type="center",
        color="white",
        fontweight="bold",
    )

    ax.set_title("Fully Covered Problems")
    ax.set_xlabel("Number of Weight Combinations")
    ax.set_ylabel("Number of Problems")

    ax.set_ylim(0, 460)

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "07_fully_covered_problems.png",
    )


def plot_default_weights(data):

    table = (
        data["defaults"]
        .set_index("pattern")
        .loc[list(PATTERNS)]
    )

    x = np.arange(len(PATTERNS))

    fig, ax = plt.subplots(figsize=(12, 6))

    for offset, column, label, color in (
        (
            -0.25,
            "mean_distance_value",
            "Mean D",
            BLUE,
        ),
        (
            0,
            "mean_risk_value",
            "Mean R",
            ORANGE,
        ),
        (
            0.25,
            "mean_objective_value",
            "Mean Z",
            GREEN,
        ),
    ):

        bars = ax.bar(
            x + offset,
            table[column],
            width=0.25,
            label=label,
            color=color,
        )

        ax.bar_label(
            bars,
            fmt="%.2f",
            fontsize=8,
            padding=3,
        )

    ax.set_xticks(x)

    ax.set_xticklabels(
        PATTERNS.values(),
        rotation=10,
    )

    ax.set_ylim(
        0,
        table["mean_distance_value"].max() * 1.2,
    )

    ax.set_title("Default Weight Evaluation (40/60)")
    ax.set_ylabel("Mean Objective Value")

    ax.legend()
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "08_default_weights.png",
    )


def main():

    print("=" * 75)
    print("M3.3.5 - WEIGHT ANALYSIS VISUALIZATION")
    print("=" * 75)

    configure_style()

    data = read_inputs()

    validate_inputs(data)

    paths = [
        plot_grid_coverage(data),
        plot_pattern_coverage(data),
        plot_classification(data),
        plot_coverage_limits(data),
        plot_objective_sensitivity(data),
        plot_weight_intervals(data),
        plot_fully_covered_problems(data),
        plot_default_weights(data),
    ]

    require(
        len(paths) == 8
        and len(set(paths)) == 8,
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
            "Unreadable image.",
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
        "stage": "M3.3.5",
        "simulation_only": True,

        "number_of_figures": len(paths),
        "figure_dpi": DPI,

        "source_weight_evaluations":
            len(data["evaluations"]),

        "source_pareto_points":
            len(data["intervals"]),

        "source_validation_passed": True,

        "image_readability_passed": True,

        "network_integration_tested": False,

        "statistical_significance_tested": False,

        "figures": records,

        "visualization_passed": True,
    }

    output = (
        TABLE_DIR
        / "weight_visualization_summary.json"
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

    print("\nWeight analysis visualization: PASSED")


if __name__ == "__main__":
    main()