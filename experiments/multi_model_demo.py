import json
import math

from pathlib import Path

import pandas as pd

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from src.multi_model_evaluation import (
    ModelEvaluationConfig,
    MultiModelEvaluationEngine,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

DISTANCES = tuple(
    float(value)
    for value in range(0, 401, 10)
)

PATTERNS = [
    "increasing",
    "recovery",
    "fluctuating",
]


def main():

    print("=" * 75)

    print(
        "M3.1.3 - MULTI-MODEL INTEGRATION DEMO"
    )

    print("=" * 75)

    scenarios = load_all_scenarios()

    config = ModelEvaluationConfig(
        radius_m=300,
        flood_shape=2.0,
    )

    engine = MultiModelEvaluationEngine(
        DISTANCES,
        config,
    )

    frame_rows = []

    sample_rows = []

    all_frames = {}

    maximum_error = 0.0

    for scenario_id, scenario in scenarios.items():

        frames = engine.evaluate_scenario(
            scenario
        )

        all_frames[scenario_id] = frames

        assert len(frames) == 7

        for frame in frames:

            frame_rows.append(
                frame.to_record()
            )

            for distance, value in zip(
                frame.distances_m,
                frame.risk_values,
            ):

                expected = (
                    frame.intensity
                    * max(
                        0.0,
                        1.0
                        - distance / config.radius_m,
                    ) ** frame.shape
                )

                error = abs(
                    expected - value
                )

                maximum_error = max(
                    maximum_error,
                    error,
                )

                assert math.isfinite(value)

                assert 0 <= value <= 1

                assert error <= 1e-10

                sample_rows.append({
                    "scenario_id":
                        frame.scenario_id,

                    "hazard_type":
                        frame.hazard_type,

                    "step":
                        frame.step,

                    "intensity":
                        frame.intensity,

                    "model_name":
                        frame.model_name,

                    "shape":
                        frame.shape,

                    "distance_m":
                        distance,

                    "risk_value":
                        value,

                    "expected_value":
                        expected,

                    "absolute_error":
                        error,

                    "simulation_only":
                        True,
                })

        print(
            f"{scenario_id:30} "
            f"| model={frames[0].model_name:6} "
            f"| frames={len(frames)} "
            f"| PASS"
        )

    comparison_rows = []

    for pattern in PATTERNS:

        fire_frames = all_frames[
            f"fire_{pattern}_v1"
        ]

        flood_frames = all_frames[
            f"flood_{pattern}_v1"
        ]

        for fire, flood in zip(
            fire_frames,
            flood_frames,
        ):

            assert fire.step == flood.step

            assert fire.intensity == flood.intensity

            differences = [
                linear - power

                for linear, power in zip(
                    fire.risk_values,
                    flood.risk_values,
                )
            ]

            assert all(
                value >= -1e-12

                for value in differences
            )

            fire_mean = (
                math.fsum(fire.risk_values)
                / len(fire.risk_values)
            )

            flood_mean = (
                math.fsum(flood.risk_values)
                / len(flood.risk_values)
            )

            comparison_rows.append({
                "pattern": pattern,

                "step": fire.step,

                "intensity": fire.intensity,

                "linear_mean": fire_mean,

                "power_mean": flood_mean,

                "absolute_mean_difference":
                    fire_mean - flood_mean,

                "maximum_sample_difference":
                    max(differences),

                "validation_passed": True,
            })

    frames_df = pd.DataFrame(frame_rows)

    samples_df = pd.DataFrame(sample_rows)

    comparisons_df = pd.DataFrame(
        comparison_rows
    )

    assert len(scenarios) == 6

    assert len(frames_df) == 42

    assert len(samples_df) == 1722

    assert len(comparisons_df) == 21

    assert not frames_df.duplicated(
        ["scenario_id", "step"]
    ).any()

    assert not samples_df.duplicated(
        [
            "scenario_id",
            "step",
            "distance_m",
        ]
    ).any()

    assert comparisons_df[
        "validation_passed"
    ].all()

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    outputs = {
        "multi_model_frames.csv":
            frames_df,

        "multi_model_samples.csv":
            samples_df,

        "multi_model_comparisons.csv":
            comparisons_df,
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

    summary = {
        "stage": "M3.1.3",

        "simulation_only": True,

        "evaluation_type":
            "abstract_model_integration",

        "number_of_models": 2,

        "number_of_scenarios":
            len(scenarios),

        "number_of_frames":
            len(frames_df),

        "samples_per_frame":
            len(DISTANCES),

        "total_sample_evaluations":
            len(samples_df),

        "paired_frame_comparisons":
            len(comparisons_df),

        "maximum_formula_error":
            maximum_error,

        "radius_m":
            config.radius_m,

        "power_shape":
            config.flood_shape,

        "network_integration_tested": False,

        "physical_hazard_model": False,

        "validation_failures": 0,

        "integration_passed": True,
    }

    output_path = (
        REPORT_DIR
        / "multi_model_integration_summary.json"
    )

    with output_path.open(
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

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print(
        "\nMulti-model integration: PASSED"
    )


if __name__ == "__main__":

    main()