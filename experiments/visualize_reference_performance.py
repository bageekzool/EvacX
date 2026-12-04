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
    PROJECT_ROOT / "reports" / "figures" / "m2_4"
)

DPI = 300

ALGORITHMS = [
    "Dijkstra",
    "A* Original",
    "A* Cached",
]

PATTERNS = [
    "connected",
    "disconnected",
    "parallel_edges",
    "zero_cost",
]

PATTERN_LABELS = [
    "Connected",
    "Disconnected",
    "Parallel Edges",
    "Zero Cost",
]

COLORS = {
    "Dijkstra": "#059669",
    "A* Original": "#64748B",
    "A* Cached": "#2563EB",
}

GREEN = "#059669"
BLUE = "#2563EB"
GRAY = "#64748B"
RED = "#DC2626"
ORANGE = "#D97706"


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


def read_csv(filename):

    return pd.read_csv(
        TABLE_DIR / filename
    )


def read_json(filename):

    with (
        TABLE_DIR / filename
    ).open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        return json.load(file)


def parse_boolean(value):

    value = str(value).strip().lower()

    if value == "true":
        return True

    if value == "false":
        return False

    raise ValueError(
        f"Invalid boolean: {value}"
    )


def read_inputs():

    data = {
        "searches": read_csv(
            "reference_validation_searches.csv"
        ),

        "graphs": read_csv(
            "reference_validation_graphs.csv"
        ),

        "validation_patterns": read_csv(
            "reference_validation_patterns.csv"
        ),

        "overall": read_csv(
            "reference_performance_overall.csv"
        ),

        "patterns": read_csv(
            "reference_performance_by_pattern.csv"
        ),

        "reachability": read_csv(
            "reference_performance_reachability.csv"
        ),

        "comparisons": read_csv(
            "reference_performance_comparisons.csv"
        ),

        "cache": read_csv(
            "reference_performance_cache.csv"
        ),

        "pairwise": read_csv(
            "reference_performance_pairwise.csv"
        ),

        "validation_summary": read_json(
            "reference_validation_summary.json"
        ),

        "performance_summary": read_json(
            "reference_performance_summary.json"
        ),
    }

    return data


def validate_inputs(data):

    expected_counts = {
        "searches": 600,
        "graphs": 40,
        "validation_patterns": 4,
        "overall": 3,
        "patterns": 12,
        "reachability": 6,
        "comparisons": 9,
        "cache": 40,
        "pairwise": 1800,
    }

    for name, expected in expected_counts.items():

        actual = len(data[name])

        assert actual == expected, (
            f"{name}: expected {expected}, "
            f"received {actual}"
        )

    validation = data["validation_summary"]

    performance = data["performance_summary"]

    assert validation["benchmark_passed"] is True

    assert performance["analysis_passed"] is True

    assert validation["simulation_only"] is True

    assert performance["simulation_only"] is True

    assert validation["constraint_violations"] == 0

    assert validation["validation_failures"] == 0

    assert performance["validation_failures"] == 0

    assert validation["number_of_cases"] == 200

    assert validation["reachable_cases"] == 180

    assert validation["unreachable_cases"] == 20

    searches = data["searches"]

    searches["found"] = searches[
        "found"
    ].map(parse_boolean)

    searches["validation_passed"] = searches[
        "validation_passed"
    ].map(parse_boolean)

    assert searches[
        "validation_passed"
    ].all()

    assert not searches.duplicated(
        ["case_id", "algorithm"]
    ).any()

    assert searches[
        "case_id"
    ].nunique() == 200

    assert set(
        searches["algorithm"]
    ) == set(ALGORITHMS)

    assert set(
        searches["pattern"]
    ) == set(PATTERNS)

    for column in [
        "runtime_ms",
        "expanded_nodes",
        "examined_edges",
    ]:

        values = searches[
            column
        ].to_numpy(dtype=float)

        assert np.isfinite(values).all()

        assert (values >= 0).all()

    assert data["overall"][
        "algorithm"
    ].is_unique

    assert data["validation_patterns"][
        "pattern"
    ].is_unique

    assert not data["patterns"].duplicated(
        ["pattern", "algorithm"]
    ).any()

    assert not data["reachability"].duplicated(
        ["case_type", "algorithm"]
    ).any()

    assert not data["comparisons"].duplicated(
        ["baseline", "candidate", "metric"]
    ).any()

    assert not data["pairwise"].duplicated(
        ["case_id", "baseline", "candidate", "metric"]
    ).any()

    comparisons = data["comparisons"]

    assert (
        comparisons["wins"]
        + comparisons["ties"]
        + comparisons["losses"]
        == 200
    ).all()

    assert (
        comparisons["cases"] == 200
    ).all()

    for algorithm in ALGORITHMS:

        raw = searches[
            searches["algorithm"] == algorithm
        ]

        row = data["overall"][
            data["overall"]["algorithm"]
            == algorithm
        ].iloc[0]

        assert len(raw) == 200

        for column in [
            "runtime_ms",
            "expanded_nodes",
            "examined_edges",
        ]:

            summary_column = f"mean_{column}"

            assert math.isclose(
                float(raw[column].mean()),
                float(row[summary_column]),
                rel_tol=1e-9,
                abs_tol=1e-8,
            )

        assert math.isclose(
            float(raw["runtime_ms"].median()),
            float(row["median_runtime_ms"]),
            rel_tol=1e-9,
            abs_tol=1e-8,
        )

        assert math.isclose(
            float(
                np.percentile(
                    raw["runtime_ms"],
                    95,
                )
            ),
            float(row["p95_runtime_ms"]),
            rel_tol=1e-9,
            abs_tol=1e-8,
        )

    cache = data["cache"]

    assert cache["graph_id"].is_unique

    assert set(
        cache["graph_id"]
    ) == set(
        data["graphs"]["graph_id"]
    )

    assert (cache["queries"] == 5).all()

    assert np.allclose(
        cache["cached_search_total_ms"]
        + cache["cache_preprocessing_ms"],

        cache["cached_full_total_ms"],

        rtol=1e-9,
        atol=1e-8,
    )

    cache_summary = performance["cache_analysis"]

    for column, summary_key in [
        (
            "original_total_ms",
            "original_total_ms",
        ),
        (
            "cached_search_total_ms",
            "cached_search_total_ms",
        ),
        (
            "cached_full_total_ms",
            "cached_full_total_ms",
        ),
        (
            "dijkstra_total_ms",
            "dijkstra_total_ms",
        ),
        (
            "cache_preprocessing_ms",
            "cache_setup_total_ms",
        ),
    ]:

        assert math.isclose(
            float(cache[column].sum()),

            float(
                cache_summary[summary_key]
            ),

            rel_tol=1e-9,
            abs_tol=1e-8,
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


def ordered_overall(data):

    return (
        data["overall"]
        .set_index("algorithm")
        .loc[ALGORITHMS]
        .reset_index()
    )


def plot_reachability(data):

    frame = (
        data["validation_patterns"]
        .set_index("pattern")
        .loc[PATTERNS]
    )

    reachable = frame[
        "reachable"
    ].to_numpy()

    unreachable = frame[
        "unreachable"
    ].to_numpy()

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    first = ax.bar(
        PATTERN_LABELS,
        reachable,
        color=GREEN,
        label="Reachable",
    )

    second = ax.bar(
        PATTERN_LABELS,
        unreachable,
        bottom=reachable,
        color=GRAY,
        label="Unreachable",
    )

    ax.bar_label(
        first,
        label_type="center",
        color="white",
        fontweight="bold",
    )

    ax.bar_label(
        second,
        labels=[
            str(value) if value > 0 else ""
            for value in unreachable
        ],
        label_type="center",
        color="white",
        fontweight="bold",
    )

    ax.set_title(
        "Reference Reachability Validation"
    )

    ax.set_ylabel("Number of Cases")

    ax.set_ylim(0, 60)

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "01_reachability_validation.png",
    )


def plot_algorithm_runtime(data):

    frame = ordered_overall(data)

    positions = np.arange(
        len(ALGORITHMS)
    )

    width = 0.24

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    metrics = [
        (
            "mean_runtime_ms",
            "Mean",
            BLUE,
        ),
        (
            "median_runtime_ms",
            "Median",
            GREEN,
        ),
        (
            "p95_runtime_ms",
            "P95",
            ORANGE,
        ),
    ]

    for index, (
        column,
        label,
        color,
    ) in enumerate(metrics):

        bars = ax.bar(
            positions + (index - 1) * width,
            frame[column],
            width,
            color=color,
            label=label,
        )

        ax.bar_label(
            bars,
            fmt="%.3f",
            padding=3,
            fontsize=9,
        )

    ax.set_xticks(positions)

    ax.set_xticklabels(ALGORITHMS)

    ax.set_title(
        "Algorithm Runtime Statistics"
    )

    ax.set_ylabel(
        "Runtime per Search (ms)"
    )

    ax.set_ylim(
        0,
        float(
            frame["p95_runtime_ms"].max()
        ) * 1.25,
    )

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "02_algorithm_runtime.png",
    )


def plot_runtime_by_pattern(data):

    positions = np.arange(
        len(PATTERNS)
    )

    width = 0.24

    fig, ax = plt.subplots(
        figsize=(12, 6)
    )

    for index, algorithm in enumerate(
        ALGORITHMS
    ):

        frame = (
            data["patterns"]
            .loc[
                data["patterns"]["algorithm"]
                == algorithm
            ]
            .set_index("pattern")
            .loc[PATTERNS]
        )

        bars = ax.bar(
            positions + (index - 1) * width,

            frame["mean_runtime_ms"],

            width,

            label=algorithm,

            color=COLORS[algorithm],
        )

        ax.bar_label(
            bars,
            fmt="%.3f",
            padding=3,
            fontsize=8,
        )

    ax.set_xticks(positions)

    ax.set_xticklabels(PATTERN_LABELS)

    ax.set_title(
        "Mean Runtime by Graph Pattern"
    )

    ax.set_ylabel("Runtime (ms)")

    ax.set_ylim(
        0,
        float(
            data["patterns"][
                "mean_runtime_ms"
            ].max()
        ) * 1.25,
    )

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "03_runtime_by_pattern.png",
    )


def plot_search_effort(data):

    positions = np.arange(
        len(PATTERNS)
    )

    width = 0.24

    fig, axes = plt.subplots(
        1,
        2,
        figsize=(15, 6),
    )

    metrics = [
        (
            "mean_expanded_nodes",
            "Expanded Nodes",
        ),
        (
            "mean_examined_edges",
            "Examined Edges",
        ),
    ]

    for ax, (
        column,
        title,
    ) in zip(axes, metrics):

        for index, algorithm in enumerate(
            ALGORITHMS
        ):

            frame = (
                data["patterns"]
                .loc[
                    data["patterns"]["algorithm"]
                    == algorithm
                ]
                .set_index("pattern")
                .loc[PATTERNS]
            )

            ax.bar(
                positions + (index - 1) * width,

                frame[column],

                width,

                color=COLORS[algorithm],

                label=algorithm,
            )

        ax.set_xticks(positions)

        ax.set_xticklabels(
            PATTERN_LABELS,
            rotation=15,
        )

        ax.set_title(title)

        ax.set_ylabel(
            "Mean Count per Search"
        )

        ax.legend()

        ax.grid(
            axis="y",
            alpha=0.2,
        )

    return save_figure(
        fig,
        "04_search_effort.png",
    )


def plot_runtime_distribution(data):

    searches = data["searches"]

    groups = [
        searches.loc[
            searches["algorithm"] == algorithm,
            "runtime_ms",
        ].to_numpy()

        for algorithm in ALGORITHMS
    ]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    boxplot = ax.boxplot(
        groups,

        patch_artist=True,

        showmeans=True,

        showfliers=True,

        meanprops={
            "marker": "D",
            "markerfacecolor": "#111827",
            "markeredgecolor": "#111827",
            "markersize": 5,
        },

        medianprops={
            "color": "#111827",
            "linewidth": 1.6,
        },

        flierprops={
            "marker": "o",
            "markersize": 4,
            "alpha": 0.5,
        },
    )

    for patch, algorithm in zip(
        boxplot["boxes"],
        ALGORITHMS,
    ):

        patch.set_facecolor(
            COLORS[algorithm]
        )

        patch.set_alpha(0.55)

    ax.set_xticks(
        [1, 2, 3]
    )

    ax.set_xticklabels(
        ALGORITHMS
    )

    ax.set_title(
        "Search Runtime Distribution"
    )

    ax.set_ylabel(
        "Runtime per Search (ms)"
    )

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "05_runtime_distribution.png",
    )


def plot_pairwise_outcomes(data):

    comparisons = data["comparisons"]

    pairs = [
        ("Dijkstra", "A* Original"),
        ("Dijkstra", "A* Cached"),
        ("A* Original", "A* Cached"),
    ]

    labels = [
        "Original vs Dijkstra",
        "Cached vs Dijkstra",
        "Cached vs Original",
    ]

    metrics = [
        ("runtime_ms", "Runtime"),
        ("expanded_nodes", "Expanded Nodes"),
        ("examined_edges", "Examined Edges"),
    ]

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(12, 11),
    )

    for ax, (
        metric,
        title,
    ) in zip(axes, metrics):

        rows = []

        for baseline, candidate in pairs:

            row = comparisons[
                (
                    comparisons["baseline"]
                    == baseline
                )
                &
                (
                    comparisons["candidate"]
                    == candidate
                )
                &
                (
                    comparisons["metric"]
                    == metric
                )
            ].iloc[0]

            rows.append(row)

        frame = pd.DataFrame(rows)

        wins = frame["wins"].to_numpy()

        ties = frame["ties"].to_numpy()

        losses = frame["losses"].to_numpy()

        bars = [
            ax.barh(
                labels,
                wins,
                color=GREEN,
                label="Win",
            ),

            ax.barh(
                labels,
                ties,
                left=wins,
                color=GRAY,
                label="Tie",
            ),

            ax.barh(
                labels,
                losses,
                left=wins + ties,
                color=RED,
                label="Loss",
            ),
        ]

        for container in bars:

            ax.bar_label(
                container,
                labels=[
                    str(int(rect.get_width()))
                    if rect.get_width() >= 12
                    else ""

                    for rect in container
                ],
                label_type="center",
                color="white",
                fontweight="bold",
            )

        ax.set_title(title)

        ax.set_xlim(0, 200)

        ax.set_xlabel("Number of Cases")

        ax.invert_yaxis()

    axes[0].legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.30),
        ncol=3,
    )

    fig.suptitle(
        "Paired Algorithm Comparisons",
        fontsize=17,
        fontweight="bold",
    )

    return save_figure(
        fig,
        "06_pairwise_outcomes.png",
    )


def plot_cache_overhead(data):

    summary = data[
        "performance_summary"
    ]["cache_analysis"]

    labels = [
        "Dijkstra",
        "A* Original",
        "A* Cached",
        "Cached + Setup",
    ]

    search_times = [
        summary["dijkstra_total_ms"],
        summary["original_total_ms"],
        summary["cached_search_total_ms"],
        summary["cached_search_total_ms"],
    ]

    setup_times = [
        0.0,
        0.0,
        0.0,
        summary["cache_setup_total_ms"],
    ]

    fig, ax = plt.subplots(
        figsize=(11, 6),
    )

    ax.bar(
        labels,
        search_times,

        color=[
            GREEN,
            GRAY,
            BLUE,
            BLUE,
        ],

        label="Search time",
    )

    ax.bar(
        labels,
        setup_times,
        bottom=search_times,
        color=ORANGE,
        label="Cache setup time",
    )

    totals = (
        np.asarray(search_times)
        + np.asarray(setup_times)
    )

    for index, total in enumerate(
        totals
    ):

        ax.text(
            index,
            total + 1,
            f"{total:.2f} ms",
            ha="center",
            fontsize=10,
        )

    ax.set_title(
        "Total Runtime Including Cache Overhead"
    )

    ax.set_ylabel(
        "Total Runtime (ms)"
    )

    ax.set_ylim(
        0,
        float(totals.max()) * 1.18,
    )

    ax.legend()

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "07_cache_overhead.png",
    )


def plot_break_even_analysis(data):

    cache = data["cache"]

    values = cache[
        "estimated_break_even_queries"
    ].dropna().to_numpy(dtype=float)

    assert len(values) > 0

    assert np.isfinite(values).all()

    assert (values >= 1).all()

    assert np.allclose(
        values,
        np.round(values),
    )

    values = values.astype(int)

    counts = (
        pd.Series(values)
        .value_counts()
        .sort_index()
    )

    unavailable = (
        len(cache) - len(values)
    )

    median = float(
        np.median(values)
    )

    assert len(values) == data[
        "performance_summary"
    ]["cache_analysis"][
        "graphs_with_break_even_estimate"
    ]

    fig, ax = plt.subplots(
        figsize=(11, 6),
    )

    labels = [
        str(value)
        for value in counts.index
    ]

    frequencies = (
        counts.values.tolist()
    )

    if unavailable > 0:

        labels.append("Unavailable")

        frequencies.append(
            unavailable
        )

    colors = [
        BLUE
        for _ in range(len(counts))
    ]

    if unavailable > 0:

        colors.append(GRAY)

    bars = ax.bar(
        labels,
        frequencies,
        color=colors,
    )

    ax.bar_label(
        bars,
        padding=4,
    )

    ax.set_title(
        "Estimated Cache Break-Even Query Count"
    )

    ax.set_xlabel(
        "Estimated Number of Queries"
    )

    ax.set_ylabel(
        "Number of Graphs"
    )

    ax.text(
        0.98,
        0.94,

        f"Median: {median:g} queries\n"
        f"Valid estimates: {len(values)}/40",

        transform=ax.transAxes,

        ha="right",

        va="top",

        bbox={
            "boxstyle": "round",
            "facecolor": "white",
            "edgecolor": "#CBD5E1",
        },
    )

    ax.set_ylim(
        0,
        max(frequencies) * 1.25,
    )

    ax.grid(
        axis="y",
        alpha=0.2,
    )

    return save_figure(
        fig,
        "08_break_even_analysis.png",
    )


def main():

    print("=" * 75)

    print(
        "M2.4.5 - REFERENCE PERFORMANCE VISUALIZATION"
    )

    print("=" * 75)

    configure_style()

    data = read_inputs()

    validate_inputs(data)

    print("Search records:", len(
        data["searches"]
    ))

    print("Graph records:", len(
        data["graphs"]
    ))

    print("Pairwise records:", len(
        data["pairwise"]
    ))

    print("\nGenerating figures...\n")

    paths = [
        plot_reachability(data),

        plot_algorithm_runtime(data),

        plot_runtime_by_pattern(data),

        plot_search_effort(data),

        plot_runtime_distribution(data),

        plot_pairwise_outcomes(data),

        plot_cache_overhead(data),

        plot_break_even_analysis(data),
    ]

    assert len(paths) == 8

    assert len(set(paths)) == 8

    figure_records = []

    for path in paths:

        assert path.is_file()

        assert path.stat().st_size > 0

        image = plt.imread(path)

        assert image.ndim in (2, 3)

        height, width = image.shape[:2]

        assert height > 0

        assert width > 0

        figure_records.append({
            "filename": path.name,

            "size_bytes":
                path.stat().st_size,

            "width_pixels": int(width),

            "height_pixels": int(height),
        })

    report = {
        "stage": "M2.4.5",

        "simulation_only": True,

        "number_of_figures": len(paths),

        "figure_dpi": DPI,

        "source_validation_passed": True,

        "image_readability_passed": True,

        "figures": figure_records,

        "visualization_passed": True,
    }

    output_path = (
        TABLE_DIR
        / "reference_visualization_summary.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL SUMMARY")

    print("=" * 75)

    print("Generated figures:", len(paths))

    print("Figure resolution:", DPI, "DPI")

    print("Source validation: PASSED")

    print("Image readability: PASSED")

    print("Output directory:", FIGURE_DIR)

    print("Saved:", output_path)

    print(
        "\nReference performance visualization: PASSED"
    )


if __name__ == "__main__":
    main()