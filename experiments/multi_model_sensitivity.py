import json
import math

from pathlib import Path

import pandas as pd
import numpy as np

from src.multi_scenario_loader import load_all_scenarios

from src.multi_model_evaluation import (
    ModelEvaluationConfig,
    MultiModelEvaluationEngine,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

SHAPES = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
RADII = (100.0, 200.0, 300.0, 400.0, 500.0)

PATTERNS = (
    "increasing",
    "recovery",
    "fluctuating",
)

DISTANCES = tuple(
    float(value)
    for value in range(0, 601, 10)
)

TOLERANCE = 1e-10


def validate_frame(linear, candidate, radius, shape):

    assert linear.step == candidate.step

    assert linear.intensity == candidate.intensity

    assert linear.model_name == "linear"

    assert candidate.model_name == "power"

    assert candidate.shape == shape

    assert linear.distances_m == DISTANCES
    assert candidate.distances_m == DISTANCES

    assert len(linear.risk_values) == len(DISTANCES)
    assert len(candidate.risk_values) == len(DISTANCES)

    maximum_error = 0.0

    for distance, first, second in zip(
        DISTANCES,
        linear.risk_values,
        candidate.risk_values,
    ):

        normalized = max(
            0.0,
            1.0 - distance / radius,
        )

        expected_linear = (
            linear.intensity * normalized
        )

        expected_power = (
            candidate.intensity
            * normalized ** shape
        )

        assert math.isfinite(first)
        assert math.isfinite(second)

        assert 0.0 <= first <= 1.0
        assert 0.0 <= second <= 1.0

        linear_error = abs(
            first - expected_linear
        )

        candidate_error = abs(
            second - expected_power
        )

        maximum_error = max(
            maximum_error,
            linear_error,
            candidate_error,
        )

        assert linear_error <= TOLERANCE
        assert candidate_error <= TOLERANCE

        if shape == 1.0:

            assert abs(
                first - second
            ) <= TOLERANCE

        elif shape > 1.0:

            assert second <= first + TOLERANCE

        else:

            assert second >= first - TOLERANCE

        if distance >= radius:

            assert first == 0.0
            assert second == 0.0

        if candidate.intensity == 0.0:

            assert first == 0.0
            assert second == 0.0

    assert math.isclose(
        candidate.risk_values[0],
        candidate.intensity,
        abs_tol=TOLERANCE,
    )

    return maximum_error


def summarize_values(values):

    array = np.asarray(
        values,
        dtype=float,
    )

    assert len(array) > 0

    assert np.isfinite(array).all()

    return {
        "mean": float(array.mean()),

        "minimum": float(array.min()),

        "maximum": float(array.max()),

        "std": float(array.std(ddof=0)),

        "positive_samples": int(
            (array > 0).sum()
        ),
    }


def calculate_relative_change(
    baseline,
    candidate,
):

    if baseline == 0.0:

        if candidate == 0.0:
            return 0.0

        return None

    return (
        100.0
        * (candidate - baseline)
        / baseline
    )


def summarize_group(group):

    linear_total = float(
        group["linear_mean"].sum()
    )

    candidate_total = float(
        group["power_mean"].sum()
    )

    return {
        "frames": int(len(group)),

        "sample_evaluations": int(
            group["number_of_samples"].sum()
        ),

        "mean_linear": float(
            group["linear_mean"].mean()
        ),

        "mean_power": float(
            group["power_mean"].mean()
        ),

        "mean_signed_difference": float(
            group[
                "signed_mean_difference"
            ].mean()
        ),

        "mean_absolute_difference": float(
            group[
                "mean_absolute_difference"
            ].mean()
        ),

        "maximum_sample_difference": float(
            group[
                "maximum_sample_difference"
            ].max()
        ),

        "relative_change_percent":
            calculate_relative_change(
                linear_total,
                candidate_total,
            ),

        "maximum_formula_error": float(
            group[
                "maximum_formula_error"
            ].max()
        ),

        "validation_failures": int(
            (~group["validation_passed"]).sum()
        ),
    }


def aggregate_results(frame_df, columns):

    rows = []

    grouped = frame_df.groupby(
        columns,
        sort=True,
    )

    for keys, group in grouped:

        if not isinstance(keys, tuple):
            keys = (keys,)

        row = dict(
            zip(columns, keys)
        )

        row.update(
            summarize_group(group)
        )

        rows.append(row)

    return pd.DataFrame(rows)


def validate_sensitivity(frame_df):

    expected_frames = (
        len(SHAPES)
        * len(RADII)
        * len(PATTERNS)
        * 7
    )

    assert len(frame_df) == expected_frames

    assert not frame_df.duplicated([
        "shape",
        "radius_m",
        "pattern",
        "step",
    ]).any()

    assert frame_df[
        "validation_passed"
    ].all()

    assert np.isfinite(
        frame_df[
            "maximum_formula_error"
        ]
    ).all()

    linear_cases = frame_df[
        frame_df["shape"] == 1.0
    ]

    assert len(linear_cases) == 105

    assert np.allclose(
        linear_cases["linear_mean"],
        linear_cases["power_mean"],
        atol=TOLERANCE,
        rtol=0.0,
    )

    shape_checks = 0

    grouped = frame_df.groupby([
        "radius_m",
        "pattern",
        "step",
    ])

    for _, group in grouped:

        ordered = group.sort_values(
            "shape"
        )

        assert len(ordered) == len(SHAPES)

        values = ordered[
            "power_mean"
        ].to_numpy(dtype=float)

        assert (
            np.diff(values) <= TOLERANCE
        ).all()

        shape_checks += 1

    radius_checks = 0

    grouped = frame_df.groupby([
        "shape",
        "pattern",
        "step",
    ])

    for _, group in grouped:

        ordered = group.sort_values(
            "radius_m"
        )

        assert len(ordered) == len(RADII)

        values = ordered[
            "power_mean"
        ].to_numpy(dtype=float)

        assert (
            np.diff(values) >= -TOLERANCE
        ).all()

        radius_checks += 1

    assert shape_checks == 105

    assert radius_checks == 126

    return {
        "linear_equivalence_cases": int(
            len(linear_cases)
        ),

        "shape_monotonicity_checks":
            shape_checks,

        "radius_monotonicity_checks":
            radius_checks,

        "all_sensitivity_checks_passed":
            True,
    }


def main():

    print("=" * 75)

    print(
        "M3.1.4 - SYNTHETIC MODEL "
        "SENSITIVITY ANALYSIS"
    )

    print("=" * 75)

    scenarios = load_all_scenarios()

    frame_rows = []

    sample_rows = []

    for radius in RADII:

        reference_engine = (
            MultiModelEvaluationEngine(
                DISTANCES,

                ModelEvaluationConfig(
                    radius_m=radius,
                    flood_shape=1.0,
                ),
            )
        )

        reference_frames = {}

        for pattern in PATTERNS:

            scenario = scenarios[
                f"fire_{pattern}_v1"
            ]

            reference_frames[pattern] = (
                reference_engine.evaluate_scenario(
                    scenario
                )
            )

        for shape in SHAPES:

            engine = MultiModelEvaluationEngine(
                DISTANCES,

                ModelEvaluationConfig(
                    radius_m=radius,
                    flood_shape=shape,
                ),
            )

            for pattern in PATTERNS:

                scenario = scenarios[
                    f"flood_{pattern}_v1"
                ]

                candidate_frames = (
                    engine.evaluate_scenario(
                        scenario
                    )
                )

                baseline_frames = (
                    reference_frames[pattern]
                )

                assert len(candidate_frames) == 7
                assert len(baseline_frames) == 7

                for linear, candidate in zip(
                    baseline_frames,
                    candidate_frames,
                ):

                    maximum_error = validate_frame(
                        linear,
                        candidate,
                        radius,
                        shape,
                    )

                    linear_values = np.asarray(
                        linear.risk_values,
                        dtype=float,
                    )

                    power_values = np.asarray(
                        candidate.risk_values,
                        dtype=float,
                    )

                    differences = (
                        power_values
                        - linear_values
                    )

                    absolute_differences = (
                        np.abs(differences)
                    )

                    linear_stats = summarize_values(
                        linear_values
                    )

                    power_stats = summarize_values(
                        power_values
                    )

                    frame_rows.append({
                        "shape": shape,

                        "radius_m": radius,

                        "pattern": pattern,

                        "step": candidate.step,

                        "intensity":
                            candidate.intensity,

                        "number_of_samples":
                            len(DISTANCES),

                        "linear_mean":
                            linear_stats["mean"],

                        "power_mean":
                            power_stats["mean"],

                        "linear_std":
                            linear_stats["std"],

                        "power_std":
                            power_stats["std"],

                        "linear_positive_samples":
                            linear_stats[
                                "positive_samples"
                            ],

                        "power_positive_samples":
                            power_stats[
                                "positive_samples"
                            ],

                        "signed_mean_difference":
                            float(
                                differences.mean()
                            ),

                        "mean_absolute_difference":
                            float(
                                absolute_differences.mean()
                            ),

                        "maximum_sample_difference":
                            float(
                                absolute_differences.max()
                            ),

                        "relative_change_percent":
                            calculate_relative_change(
                                linear_stats["mean"],
                                power_stats["mean"],
                            ),

                        "maximum_formula_error":
                            maximum_error,

                        "validation_passed": True,

                        "simulation_only": True,
                    })

                    for distance, first, second in zip(
                        DISTANCES,
                        linear_values,
                        power_values,
                    ):

                        sample_rows.append({
                            "shape": shape,

                            "radius_m": radius,

                            "pattern": pattern,

                            "step": candidate.step,

                            "intensity":
                                candidate.intensity,

                            "distance_m": distance,

                            "linear_value":
                                float(first),

                            "power_value":
                                float(second),

                            "signed_difference":
                                float(
                                    second - first
                                ),

                            "absolute_difference":
                                float(
                                    abs(second - first)
                                ),
                        })

            print(
                f"Radius={radius:6.1f} "
                f"| Shape={shape:3.1f} "
                f"| Frames=21 "
                f"| PASS"
            )

    frames = pd.DataFrame(frame_rows)

    samples = pd.DataFrame(sample_rows)

    checks = validate_sensitivity(
        frames
    )

    assert len(frames) == 630

    assert len(samples) == 38430

    assert not samples.duplicated([
        "shape",
        "radius_m",
        "pattern",
        "step",
        "distance_m",
    ]).any()

    by_shape = aggregate_results(
        frames,
        ["shape"],
    )

    by_radius = aggregate_results(
        frames,
        ["radius_m"],
    )

    by_combination = aggregate_results(
        frames,
        ["shape", "radius_m"],
    )

    by_pattern = aggregate_results(
        frames,
        ["pattern", "shape"],
    )

    assert len(by_shape) == 6

    assert len(by_radius) == 5

    assert len(by_combination) == 30

    assert len(by_pattern) == 18

    maximum_error = float(
        frames[
            "maximum_formula_error"
        ].max()
    )

    assert maximum_error <= TOLERANCE

    summary = {
        "stage": "M3.1.4",

        "simulation_only": True,

        "experiment_type":
            "abstract_model_sensitivity_analysis",

        "number_of_shapes":
            len(SHAPES),

        "number_of_radii":
            len(RADII),

        "number_of_patterns":
            len(PATTERNS),

        "parameter_combinations":
            len(SHAPES) * len(RADII),

        "number_of_frames":
            len(frames),

        "samples_per_frame":
            len(DISTANCES),

        "paired_sample_records":
            len(samples),

        "candidate_sample_evaluations":
            len(samples),

        "shape_summary_rows":
            len(by_shape),

        "radius_summary_rows":
            len(by_radius),

        "combination_summary_rows":
            len(by_combination),

        "pattern_summary_rows":
            len(by_pattern),

        "maximum_formula_error":
            maximum_error,

        "validation_failures": 0,

        "network_integration_tested": False,

        "physical_hazard_model": False,

        **checks,

        "benchmark_passed": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    outputs = {
        "multi_model_sensitivity_frames.csv":
            frames,

        "multi_model_sensitivity_samples.csv":
            samples,

        "multi_model_sensitivity_by_shape.csv":
            by_shape,

        "multi_model_sensitivity_by_radius.csv":
            by_radius,

        "multi_model_sensitivity_combinations.csv":
            by_combination,

        "multi_model_sensitivity_by_pattern.csv":
            by_pattern,
    }

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            REPORT_DIR / filename,
            index=False,
        )

        print(
            f"Saved: {filename} "
            f"| rows={len(dataframe)}"
        )

    summary_path = (
        REPORT_DIR
        / "multi_model_sensitivity_summary.json"
    )

    with summary_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nSHAPE SENSITIVITY")

    print(
        by_shape.to_string(
            index=False
        )
    )

    print("\nRADIUS SENSITIVITY")

    print(
        by_radius.to_string(
            index=False
        )
    )

    print("\nFINAL SUMMARY")

    print("=" * 75)

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print(
        "\nMulti-model sensitivity analysis: PASSED"
    )


if __name__ == "__main__":
    main()