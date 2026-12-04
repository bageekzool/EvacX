import json

from pathlib import Path

import pandas as pd

from src.decision_policy import PolicyConfig

from src.solution_selection import (
    SelectionPolicy,
)

from src.temporal_policy import (
    evaluate_temporal_policy,
    summarize_temporal_records,
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[1]

REPORT_DIR = (
    PROJECT_ROOT / "reports" / "tables"
)


def main():

    frames = [
        {"A": 10.0, "B": 12.0, "C": 13.0},
        {"A": 10.0, "B": 9.7, "C": 13.0},
        {"A": 10.0, "B": 9.5, "C": 12.0},
        {"A": 10.0, "B": 9.0, "C": 8.5},
        {"A": 10.0, "B": 9.0, "C": 8.9},
        {"A": 9.0, "B": 8.8, "C": 8.9},
        {"A": 8.0, "B": 9.0, "C": 10.0},
    ]

    config = PolicyConfig(
        improvement_threshold=0.05
    )

    rows = []

    summaries = {}

    print("=" * 70)
    print("ABSTRACT TEMPORAL POLICY EVALUATION")
    print("=" * 70)

    print("Frames:", len(frames))

    print("Solutions per frame:", 3)

    print(
        "Improvement threshold:",
        config.improvement_threshold,
    )

    for policy in SelectionPolicy:

        print("\nPOLICY:", policy.value)

        print("-" * 70)

        records = evaluate_temporal_policy(
            frames,
            policy,
            config,
        )

        for record in records:

            rows.append(
                record.to_dict()
            )

            print(
                f"Step={record.step} | "
                f"Selected={record.selected_solution} | "
                f"Cost={record.selected_cost:.2f} | "
                f"Best={record.optimal_cost:.2f} | "
                f"Gap={record.objective_gap:.2f} | "
                f"Changed={record.changed}"
            )

        summaries[policy.value] = (
            summarize_temporal_records(
                records
            )
        )

    best = summaries["always_best"]

    threshold = summaries["threshold_based"]

    switch_reduction = (
        best["solution_changes"]
        - threshold["solution_changes"]
    )

    switch_reduction_percent = (
        100 * switch_reduction
        / best["solution_changes"]
        if best["solution_changes"] > 0
        else None
    )

    output = {
        "experiment_type":
            "abstract_temporal_optimization",

        "simulation_only": True,

        "total_frames": len(frames),

        "solutions_per_frame": 3,

        "threshold":
            config.improvement_threshold,

        "total_policy_records":
            len(rows),

        "policies": summaries,

        "comparison": {
            "switch_reduction":
                switch_reduction,

            "switch_reduction_percent":
                switch_reduction_percent,

            "additional_objective_cost": (
                threshold["total_selected_cost"]
                - best["total_selected_cost"]
            ),

            "relative_total_gap_percent":
                threshold[
                    "relative_total_gap_percent"
                ],
        },
    }

    assert len(rows) == 14

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR
        / "temporal_policy_demo_results.csv"
    )

    json_path = (
        REPORT_DIR
        / "temporal_policy_demo_summary.json"
    )

    pd.DataFrame(rows).to_csv(
        csv_path,
        index=False,
    )

    with json_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL SUMMARY")

    print(json.dumps(
        output,
        indent=4,
    ))

    print("\nSaved:", csv_path)

    print("Saved:", json_path)

    print(
        "\nTemporal policy evaluation: PASSED"
    )


if __name__ == "__main__":
    main()