import json

from pathlib import Path

import pandas as pd

from src.decision_policy import PolicyConfig

from src.solution_selection import SelectionPolicy

from src.advanced_temporal_policy import (
    evaluate_advanced_temporal_policy,
    summarize_advanced_records,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

FRAMES = [
    {"A": 10, "B": 12, "C": 14},
    {"A": 10, "B": 9.7, "C": 13},
    {"A": None, "B": 9, "C": 11},
    {"A": None, "B": None, "C": None},
    {"A": 8, "B": 9, "C": 12},
    {"A": 8, "B": 7.8, "C": 11},
    {"A": 8, "B": 7, "C": 10},
    {"A": 8, "B": 7, "C": 10},
]


def main():

    print("=" * 75)

    print(
        "M3.2.2 - ADVANCED TEMPORAL POLICY DEMO"
    )

    print("=" * 75)

    config = PolicyConfig(
        improvement_threshold=0.05
    )

    all_records = []

    policy_summaries = {}

    for policy in SelectionPolicy:

        records = evaluate_advanced_temporal_policy(
            FRAMES,
            policy=policy,
            config=config,
        )

        summary = summarize_advanced_records(
            records
        )

        policy_summaries[policy.value] = summary

        print(f"\nPolicy: {policy.value}")

        for frame, record in zip(
            FRAMES,
            records,
        ):

            available = {
                key: value

                for key, value in frame.items()

                if value is not None
            }

            if not available:

                assert record.selected_solution is None

                assert record.selected_cost is None

            else:

                assert record.selected_solution in available

                assert record.selected_cost == available[
                    record.selected_solution
                ]

                assert record.optimal_cost == min(
                    available.values()
                )

            all_records.append(
                record.to_dict()
            )

            print(
                f"Step={record.step} "
                f"| Selected={str(record.selected_solution):4} "
                f"| Cost={str(record.selected_cost):5} "
                f"| Event={record.event}"
            )

    baseline = policy_summaries[
        SelectionPolicy.ALWAYS_BEST.value
    ]

    candidate = policy_summaries[
        SelectionPolicy.THRESHOLD_BASED.value
    ]

    assert len(all_records) == 16

    assert baseline["available_steps"] == 7
    assert candidate["available_steps"] == 7

    assert baseline["total_objective_gap"] == 0

    assert baseline["solution_losses"] == 1
    assert candidate["solution_losses"] == 1

    assert baseline["solution_recoveries"] == 1
    assert candidate["solution_recoveries"] == 1

    assert baseline["total_switches"] == 2
    assert candidate["total_switches"] == 2

    results = pd.DataFrame(all_records)

    assert not results.duplicated(
        ["policy", "step"]
    ).any()

    summary = {
        "stage": "M3.2.2",

        "simulation_only": True,

        "experiment_type":
            "abstract_temporal_policy_evaluation",

        "number_of_policies": 2,

        "number_of_frames": len(FRAMES),

        "number_of_records": len(results),

        "improvement_threshold": 0.05,

        "policy_summaries": policy_summaries,

        "validation_failures": 0,

        "network_integration_tested": False,

        "vehicle_movement_simulated": False,

        "demo_passed": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results.to_csv(
        REPORT_DIR / "advanced_temporal_demo_results.csv",
        index=False,
    )

    output = (
        REPORT_DIR
        / "advanced_temporal_demo_summary.json"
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

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print("\nAdvanced temporal policy demo: PASSED")


if __name__ == "__main__":

    main()