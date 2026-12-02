import json

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLES_DIR = PROJECT_ROOT / "reports" / "tables"

FIGURES_DIR = (
    PROJECT_ROOT / "reports" / "figures" / "week1"
)

ALGORITHMS = [
    "Dijkstra",
    "A* Original",
    "A* Cached",
]

KEYS = [
    "dijkstra",
    "astar_original",
    "astar_cached",
]

COLORS = [
    "#64748B",
    "#2563EB",
    "#059669",
]


def load_json(filename):

    path = TABLES_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(path)

    with path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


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

    if not path.is_file():
        raise RuntimeError(
            f"Figure was not created: {path}"
        )

    print("Generated:", path.name)


def bar_comparison(
    values,
    title,
    ylabel,
    filename,
    decimals=2,
):

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    bars = ax.bar(
        ALGORITHMS,
        values,
        color=COLORS,
        width=0.58,
    )

    ax.set_title(
        title,
        fontweight="bold",
        pad=18,
    )

    ax.set_ylabel(ylabel)

    ax.set_ylim(
        0, max(values) * 1.22
    )

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    ax.set_axisbelow(True)

    for bar, value in zip(bars, values):

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(values) * 0.025,
            f"{value:.{decimals}f}",
            ha="center",
            fontweight="bold",
        )

    fig.text(
        0.5,
        0.01,
        "Kirsehir road network | "
        "100 OD pairs | 5 repetitions",
        ha="center",
        fontsize=9,
        color="#64748B",
    )

    fig.subplots_adjust(bottom=0.15)

    save_figure(fig, filename)


def plot_profiling(profile):

    share = profile[
        "mean_initialization_share_percent"
    ]

    values = [
        share,
        100 - share,
    ]

    fig, ax = plt.subplots(
        figsize=(8, 6)
    )

    ax.pie(
        values,
        labels=[
            "Heuristic initialization",
            "Remaining operations",
        ],
        colors=[
            "#D97706",
            "#2563EB",
        ],
        autopct="%1.2f%%",
        startangle=90,
        wedgeprops={
            "width": 0.42,
            "edgecolor": "white",
        },
    )

    ax.text(
        0,
        0,
        f"{profile['mean_astar_total_ms']:.3f}\nms",
        ha="center",
        va="center",
        fontsize=16,
        fontweight="bold",
    )

    ax.set_title(
        "Original A* Performance Profiling",
        fontweight="bold",
        pad=20,
    )

    save_figure(
        fig,
        "04_astar_profiling.png",
    )


def plot_runtime_distribution(results):

    columns = [
        f"{key}_runtime_ms"
        for key in KEYS
    ]

    values = [
        results[column].to_numpy()
        for column in columns
    ]

    fig, ax = plt.subplots(
        figsize=(9, 5.5)
    )

    boxes = ax.boxplot(
        values,
        tick_labels=ALGORITHMS,
        patch_artist=True,
        showmeans=True,
    )

    for box, color in zip(
        boxes["boxes"], COLORS
    ):
        box.set_facecolor(color)
        box.set_alpha(0.75)

    ax.set_title(
        "Runtime Distribution Across 100 Cases",
        fontweight="bold",
        pad=18,
    )

    ax.set_ylabel("Runtime (ms)")

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    save_figure(
        fig,
        "05_runtime_distribution.png",
    )


def plot_test_results():

    modules = [
        "Environment",
        "Road Network",
        "Optimization Model",
        "Graph Integration",
        "Dijkstra",
        "A* and Heuristic",
        "Geographic Cache",
    ]

    passed = [
        12, 13, 44, 22, 49, 73, 30
    ]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    bars = ax.barh(
        modules,
        passed,
        color="#059669",
    )

    ax.invert_yaxis()

    ax.set_xlim(
        0, max(passed) * 1.2
    )

    ax.set_xlabel("Passed tests")

    ax.set_title(
        "Automated Test Results by Module",
        fontweight="bold",
        pad=18,
    )

    for bar, value in zip(
        bars, passed
    ):

        ax.text(
            value + 1,
            bar.get_y() + bar.get_height() / 2,
            str(value),
            va="center",
            fontweight="bold",
        )

    ax.grid(
        axis="x",
        alpha=0.15,
    )

    fig.text(
        0.5,
        0.01,
        "Recorded result: 243 passed, 0 failed",
        ha="center",
        fontsize=10,
    )

    save_figure(
        fig,
        "06_test_results.png",
    )


def main():

    configure_style()

    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    benchmark = load_json(
        "cached_benchmark_summary.json"
    )

    profile = load_json(
        "astar_profile_summary.json"
    )

    results = pd.read_csv(
        TABLES_DIR
        / "cached_benchmark_results.csv"
    )

    if not benchmark["benchmark_passed"]:
        raise ValueError(
            "Benchmark did not pass."
        )

    if len(results) != benchmark["cases"]:
        raise ValueError(
            "Benchmark case count mismatch."
        )

    print("=" * 65)
    print("WEEK 1 SCIENTIFIC VISUALIZATION")
    print("=" * 65)

    bar_comparison(
        [
            benchmark[key]["mean_runtime_ms"]
            for key in KEYS
        ],
        "Mean Runtime Comparison",
        "Runtime (ms)",
        "01_runtime_comparison.png",
        decimals=3,
    )

    bar_comparison(
        [
            benchmark[key]["mean_expanded_nodes"]
            for key in KEYS
        ],
        "Expanded Nodes Comparison",
        "Mean expanded nodes",
        "02_expanded_nodes.png",
    )

    bar_comparison(
        [
            benchmark[key]["mean_examined_edges"]
            for key in KEYS
        ],
        "Examined Edges Comparison",
        "Mean examined edges",
        "03_examined_edges.png",
    )

    plot_profiling(profile)

    plot_runtime_distribution(results)

    plot_test_results()

    expected_files = [
        "01_runtime_comparison.png",
        "02_expanded_nodes.png",
        "03_examined_edges.png",
        "04_astar_profiling.png",
        "05_runtime_distribution.png",
        "06_test_results.png",
    ]

    for filename in expected_files:

        path = FIGURES_DIR / filename

        assert path.is_file()
        assert path.stat().st_size > 0

    print("\nFigures generated:", len(expected_files))

    print("Output directory:", FIGURES_DIR)

    print("\nWeek 1 visualization: PASSED")


if __name__ == "__main__":
    main()