import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = PROJECT_ROOT / "reports" / "tables"

FIGURE_DIR = PROJECT_ROOT / "reports" / "figures" / "m3_1"

DPI = 300
TOLERANCE = 1e-10

SHAPES = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
RADII = [100, 200, 300, 400, 500]

PATTERNS = [
    "increasing",
    "recovery",
    "fluctuating",
]

BLUE = "#2563EB"
GREEN = "#059669"
GRAY = "#64748B"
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

    with (TABLE_DIR / filename).open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        return json.load(file)


def read_inputs():

    return {
        "frames": read_csv(
            "multi_model_sensitivity_frames.csv"
        ),

        "samples": read_csv(
            "multi_model_sensitivity_samples.csv"
        ),

        "shapes": read_csv(
            "multi_model_sensitivity_by_shape.csv"
        ),

        "radii": read_csv(
            "multi_model_sensitivity_by_radius.csv"
        ),

        "combinations": read_csv(
            "multi_model_sensitivity_combinations.csv"
        ),

        "patterns": read_csv(
            "multi_model_sensitivity_by_pattern.csv"
        ),

        "temporal": read_csv(
            "multi_model_comparisons.csv"
        ),

        "summary": read_json(
            "multi_model_sensitivity_summary.json"
        ),

        "integration_summary": read_json(
            "multi_model_integration_summary.json"
        ),
    }


def require(condition, message):

    if not condition:

        raise ValueError(message)


def validate_inputs(data):

    expected_counts = {
        "frames": 630,
        "samples": 38430,
        "shapes": 6,
        "radii": 5,
        "combinations": 30,
        "patterns": 18,
        "temporal": 21,
    }

    for name, expected in expected_counts.items():

        actual = len(data[name])

        require(
            actual == expected,
            f"{name}: expected {expected}, got {actual}",
        )

    summary = data["summary"]

    require(
        summary["benchmark_passed"] is True,
        "Sensitivity benchmark did not pass.",
    )

    require(
        summary["simulation_only"] is True,
        "Expected simulation-only data.",
    )

    require(
        summary["validation_failures"] == 0,
        "Validation failures found.",
    )

    require(
        summary["all_sensitivity_checks_passed"] is True,
        "Sensitivity checks failed.",
    )

    require(
        summary["maximum_formula_error"] <= TOLERANCE,
        "Formula error exceeds tolerance.",
    )

    require(
        data["integration_summary"]["integration_passed"] is True,
        "Model integration did not pass.",
    )

    frames = data["frames"]
    samples = data["samples"]

    require(
        not frames.duplicated([
            "shape",
            "radius_m",
            "pattern",
            "step",
        ]).any(),
        "Duplicate frame records.",
    )

    require(
        not samples.duplicated([
            "shape",
            "radius_m",
            "pattern",
            "step",
            "distance_m",
        ]).any(),
        "Duplicate sample records.",
    )

    require(
        set(frames["shape"]) == set(SHAPES),
        "Unexpected shape parameters.",
    )

    require(
        set(frames["radius_m"]) == set(RADII),
        "Unexpected radius parameters.",
    )

    require(
        set(frames["pattern"]) == set(PATTERNS),
        "Unexpected scenario patterns.",
    )

    for column in ["linear_value", "power_value"]:

        values = samples[column].to_numpy(
            dtype=float
        )

        require(
            np.isfinite(values).all(),
            f"Non-finite values in {column}.",
        )

        require(
            ((values >= 0) & (values <= 1)).all(),
            f"Invalid normalized values in {column}.",
        )

    expected_linear = (
        samples["intensity"].to_numpy(dtype=float)
        * np.maximum(
            0.0,
            1.0
            - samples["distance_m"].to_numpy(dtype=float)
            / samples["radius_m"].to_numpy(dtype=float),
        )
    )

    expected_power = (
        samples["intensity"].to_numpy(dtype=float)
        * np.maximum(
            0.0,
            1.0
            - samples["distance_m"].to_numpy(dtype=float)
            / samples["radius_m"].to_numpy(dtype=float),
        ) ** samples["shape"].to_numpy(dtype=float)
    )

    require(
        np.allclose(
            samples["linear_value"],
            expected_linear,
            atol=TOLERANCE,
            rtol=0.0,
        ),
        "Linear formula verification failed.",
    )

    require(
        np.allclose(
            samples["power_value"],
            expected_power,
            atol=TOLERANCE,
            rtol=0.0,
        ),
        "Power formula verification failed.",
    )

    linear_cases = samples[
        samples["shape"] == 1.0
    ]

    require(
        len(linear_cases) == 6405,
        "Unexpected linear equivalence sample count.",
    )

    require(
        np.allclose(
            linear_cases["linear_value"],
            linear_cases["power_value"],
            atol=TOLERANCE,
            rtol=0.0,
        ),
        "Linear equivalence failed.",
    )

    for keys, group in samples.groupby([
        "shape",
        "radius_m",
        "pattern",
        "step",
    ]):

        require(
            len(group) == 61,
            f"Invalid sample count: {keys}",
        )

    for shape in SHAPES:

        group = frames[
            frames["shape"] == shape
        ]

        row = data["shapes"][
            data["shapes"]["shape"] == shape
        ]

        require(
            len(row) == 1,
            f"Invalid shape summary: {shape}",
        )

        require(
            np.isclose(
                group["power_mean"].mean(),
                row["mean_power"].iloc[0],
                atol=TOLERANCE,
            ),
            f"Shape summary mismatch: {shape}",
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


def plot_model_profiles(data):

    samples = data["samples"]

    subset = samples[
        (samples["radius_m"] == 300)
        & (samples["pattern"] == "increasing")
        & (samples["step"] == 6)
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    for shape in SHAPES:

        group = subset[
            subset["shape"] == shape
        ].sort_values("distance_m")

        require(
            len(group) == 61,
            "Missing profile samples.",
        )

        ax.plot(
            group["distance_m"],
            group["power_value"],
            linewidth=2,
            linestyle="--" if shape == 1 else "-",
            label=f"p = {shape:g}",
        )

    ax.set_title("Synthetic Model Profiles")
    ax.set_xlabel("Synthetic Distance (m)")
    ax.set_ylabel("Normalized Model Value")
    ax.set_ylim(-0.02, 1.05)

    ax.grid(alpha=0.2)
    ax.legend()

    return save_figure(
        fig,
        "01_model_profiles.png",
    )


def plot_shape_sensitivity(data):

    frame = data["shapes"].sort_values("shape")

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        frame["shape"],
        frame["mean_linear"],
        "--",
        color=GRAY,
        linewidth=2,
        label="Linear reference",
    )

    ax.plot(
        frame["shape"],
        frame["mean_power"],
        marker="o",
        color=BLUE,
        linewidth=2.5,
        label="Power model",
    )

    for x, y in zip(
        frame["shape"],
        frame["mean_power"],
    ):

        ax.annotate(
            f"{y:.4f}",
            (x, y),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
        )

    ax.set_title("Shape Parameter Sensitivity")
    ax.set_xlabel("Shape Parameter (p)")
    ax.set_ylabel("Mean Normalized Value")
    ax.set_xticks(SHAPES)
    ax.set_ylim(0, 0.21)

    ax.legend()
    ax.grid(alpha=0.2)

    return save_figure(
        fig,
        "02_shape_sensitivity.png",
    )


def plot_radius_sensitivity(data):

    frame = data["radii"].sort_values("radius_m")

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(
        frame["radius_m"],
        frame["mean_linear"],
        marker="s",
        color=GRAY,
        linewidth=2,
        label="Linear reference",
    )

    ax.plot(
        frame["radius_m"],
        frame["mean_power"],
        marker="o",
        color=BLUE,
        linewidth=2.5,
        label="Power: average across shapes",
    )

    ax.set_title("Synthetic Radius Sensitivity")
    ax.set_xlabel("Synthetic Radius (m)")
    ax.set_ylabel("Mean Normalized Value")
    ax.set_xticks(RADII)
    ax.set_ylim(bottom=0)

    ax.grid(alpha=0.2)
    ax.legend()

    return save_figure(
        fig,
        "03_radius_sensitivity.png",
    )


def plot_parameter_heatmap(data):

    matrix = (
        data["combinations"]
        .pivot(
            index="shape",
            columns="radius_m",
            values="mean_power",
        )
        .reindex(
            index=SHAPES,
            columns=RADII,
        )
    )

    values = matrix.to_numpy(dtype=float)

    require(
        np.isfinite(values).all(),
        "Invalid heatmap values.",
    )

    fig, ax = plt.subplots(figsize=(10, 7))

    image = ax.imshow(
        values,
        cmap="viridis",
        aspect="auto",
        vmin=0,
    )

    ax.set_xticks(np.arange(len(RADII)))
    ax.set_xticklabels(RADII)

    ax.set_yticks(np.arange(len(SHAPES)))
    ax.set_yticklabels(
        [f"{value:g}" for value in SHAPES]
    )

    midpoint = values.max() / 2

    for i in range(len(SHAPES)):

        for j in range(len(RADII)):

            value = values[i, j]

            ax.text(
                j,
                i,
                f"{value:.3f}",
                ha="center",
                va="center",
                color=(
                    "black"
                    if value > midpoint
                    else "white"
                ),
                fontsize=10,
            )

    ax.set_title("Combined Parameter Sensitivity")
    ax.set_xlabel("Synthetic Radius (m)")
    ax.set_ylabel("Shape Parameter (p)")

    colorbar = fig.colorbar(
        image,
        ax=ax,
    )

    colorbar.set_label(
        "Mean Normalized Value"
    )

    return save_figure(
        fig,
        "04_parameter_heatmap.png",
    )


def plot_relative_change(data):

    frame = data["shapes"].sort_values("shape")

    values = frame[
        "relative_change_percent"
    ].to_numpy()

    colors = [
        ORANGE if value > 0
        else BLUE if value < 0
        else GRAY
        for value in values
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(
        [f"{shape:g}" for shape in frame["shape"]],
        values,
        color=colors,
    )

    ax.bar_label(
        bars,
        labels=[
            f"{value:+.2f}%"
            for value in values
        ],
        padding=4,
    )

    ax.axhline(
        0,
        color="#111827",
        linewidth=1,
    )

    ax.set_title("Relative Change from Linear Reference")
    ax.set_xlabel("Shape Parameter (p)")
    ax.set_ylabel("Relative Change (%)")
    ax.set_ylim(-70, 45)

    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "05_relative_change.png",
    )


def plot_temporal_comparison(data):

    frame = data["temporal"]

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(11, 11),
        sharex=True,
        sharey=True,
    )

    for ax, pattern in zip(
        axes,
        PATTERNS,
    ):

        group = frame[
            frame["pattern"] == pattern
        ].sort_values("step")

        require(
            len(group) == 7,
            f"Missing temporal pattern: {pattern}",
        )

        ax.plot(
            group["step"],
            group["linear_mean"],
            marker="o",
            color=GRAY,
            linewidth=2,
            label="Linear",
        )

        ax.plot(
            group["step"],
            group["power_mean"],
            marker="s",
            color=BLUE,
            linewidth=2,
            label="Power (p=2)",
        )

        ax.set_title(pattern.capitalize())

        ax.set_ylabel("Mean Value")

        ax.set_ylim(0, 0.43)

        ax.legend()
        ax.grid(alpha=0.2)

    axes[-1].set_xlabel("Simulation Step")
    axes[-1].set_xticks(range(7))

    fig.suptitle(
        "Temporal Model Comparison",
        fontsize=17,
        fontweight="bold",
    )

    return save_figure(
        fig,
        "06_temporal_comparison.png",
    )


def plot_absolute_difference(data):

    samples = data["samples"]

    groups = [
        samples.loc[
            samples["shape"] == shape,
            "absolute_difference",
        ].to_numpy(dtype=float)

        for shape in SHAPES
    ]

    fig, ax = plt.subplots(figsize=(11, 6))

    boxplot = ax.boxplot(
        groups,
        patch_artist=True,
        showmeans=True,
        showfliers=True,
    )

    for patch in boxplot["boxes"]:

        patch.set_facecolor(BLUE)
        patch.set_alpha(0.45)

    ax.set_xticks(
        range(1, len(SHAPES) + 1)
    )

    ax.set_xticklabels(
        [f"{value:g}" for value in SHAPES]
    )

    ax.set_title(
        "Absolute Difference Distribution"
    )

    ax.set_xlabel("Shape Parameter (p)")

    ax.set_ylabel(
        "Absolute Difference from Linear Reference"
    )

    ax.set_ylim(bottom=-0.01)
    ax.grid(axis="y", alpha=0.2)

    return save_figure(
        fig,
        "07_absolute_difference.png",
    )


def plot_validation_summary(data):

    summary = data["summary"]

    labels = [
        "Linear equivalence",
        "Shape monotonicity",
        "Radius monotonicity",
    ]

    values = [
        summary["linear_equivalence_cases"],
        summary["shape_monotonicity_checks"],
        summary["radius_monotonicity_checks"],
    ]

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.barh(
        labels,
        values,
        color=GREEN,
    )

    ax.bar_label(
        bars,
        labels=[
            f"{value}/{value} passed"
            for value in values
        ],
        padding=5,
    )

    ax.set_title(
        "Mathematical Validation Summary"
    )

    ax.set_xlabel("Number of Passed Checks")
    ax.set_xlim(0, max(values) * 1.3)

    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.2)

    return save_figure(
        fig,
        "08_validation_summary.png",
    )


def main():

    print("=" * 75)

    print(
        "M3.1.5 - MULTI-MODEL SENSITIVITY VISUALIZATION"
    )

    print("=" * 75)

    configure_style()

    data = read_inputs()

    validate_inputs(data)

    print("Frame records:", len(data["frames"]))
    print("Sample records:", len(data["samples"]))

    print("\nGenerating figures...\n")

    paths = [
        plot_model_profiles(data),
        plot_shape_sensitivity(data),
        plot_radius_sensitivity(data),
        plot_parameter_heatmap(data),
        plot_relative_change(data),
        plot_temporal_comparison(data),
        plot_absolute_difference(data),
        plot_validation_summary(data),
    ]

    require(
        len(paths) == 8
        and len(set(paths)) == 8,
        "Unexpected generated figure count.",
    )

    figure_records = []

    for path in paths:

        require(
            path.is_file(),
            f"Missing figure: {path}",
        )

        require(
            path.stat().st_size > 0,
            f"Empty figure: {path}",
        )

        image = plt.imread(path)

        require(
            image.ndim in (2, 3),
            f"Unreadable image: {path}",
        )

        height, width = image.shape[:2]

        require(
            height > 0 and width > 0,
            f"Invalid image dimensions: {path}",
        )

        figure_records.append({
            "filename": path.name,

            "size_bytes": path.stat().st_size,

            "width_pixels": int(width),

            "height_pixels": int(height),
        })

    summary = {
        "stage": "M3.1.5",

        "simulation_only": True,

        "number_of_figures": len(paths),

        "figure_dpi": DPI,

        "source_frame_records": len(data["frames"]),

        "source_sample_records": len(data["samples"]),

        "source_validation_passed": True,

        "image_readability_passed": True,

        "physical_hazard_model": False,

        "network_integration_tested": False,

        "figures": figure_records,

        "visualization_passed": True,
    }

    output = (
        TABLE_DIR
        / "multi_model_visualization_summary.json"
    )

    with output.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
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
    print("Saved:", output)

    print(
        "\nMulti-model visualization: PASSED"
    )


if __name__ == "__main__":

    main()