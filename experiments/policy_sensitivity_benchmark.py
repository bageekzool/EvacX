import json
import math
import random

from pathlib import Path
from time import perf_counter

import pandas as pd

from src.decision_policy import PolicyConfig

from src.solution_selection import (
    SelectionPolicy,
)

from src.temporal_policy import (
    evaluate_temporal_policy,
    summarize_temporal_records,
)

from src.synthetic_cost_generator import (
    CostPattern,
    GeneratorConfig,
    generate_cost_frames,
    summarize_frames,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

MASTER_SEED = 42

TRIALS_PER_PATTERN = 100

NUMBER_OF_STEPS = 50

NUMBER_OF_SOLUTIONS = 5

THRESHOLDS = [
    0.0,
    0.01,
    0.025,
    0.05,
    0.10,
    0.15,
    0.20,
]

TOLERANCE = 1e-8


def create_policy_settings():

    settings = [
        (
            "always_best",
            SelectionPolicy.ALWAYS_BEST,
            0.0,
        )
    ]

    for threshold in THRESHOLDS:

        name = (
            f"threshold_{threshold * 100:g}"
        )

        settings.append(
            (
                name,
                SelectionPolicy.THRESHOLD_BASED,
                threshold,
            )
        )

    return settings


def validate_records(
    frames,
    records,
    threshold,
    policy,
):

    assert len(records) == len(frames)

    previous = None

    for step, (frame, record) in enumerate(
        zip(frames, records)
    ):

        assert record.step == step

        assert record.selected_solution in frame

        expected_cost = frame[
            record.selected_solution
        ]

        optimal_cost = min(frame.values())

        assert math.isclose(
            record.selected_cost,
            expected_cost,
            rel_tol=1e-9,
            abs_tol=TOLERANCE,
        )

        assert math.isclose(
            record.optimal_cost,
            optimal_cost,
            rel_tol=1e-9,
            abs_tol=TOLERANCE,
        )

        expected_gap = (
            expected_cost - optimal_cost
        )

        assert expected_gap >= -TOLERANCE

        assert math.isclose(
            record.objective_gap,
            max(0.0, expected_gap),
            rel_tol=1e-9,
            abs_tol=TOLERANCE,
        )

        if policy == SelectionPolicy.ALWAYS_BEST:

            assert record.objective_gap <= TOLERANCE

        else:

            # For this abstract positive-cost problem:
            # selected_cost * (1 - threshold)
            # must not exceed the minimum cost.

            assert (
                record.selected_cost
                * (1.0 - threshold)
                <= optimal_cost + TOLERANCE
            )

        assert record.previous_solution == previous

        expected_changed = (
            previous is not None
            and record.selected_solution != previous
        )

        assert record.changed == expected_changed

        previous = record.selected_solution


def compare_switch_counts(
    baseline_switches,
    current_switches,
):

    difference = (
        baseline_switches - current_switches
    )

    if difference > 0:
        outcome = "win"

    elif difference < 0:
        outcome = "loss"

    else:
        outcome = "tie"

    reduction_percent = (
        100.0 * difference / baseline_switches
        if baseline_switches > 0
        else None
    )

    return (
        difference,
        reduction_percent,
        outcome,
    )


def evaluate_trial(
    pattern,
    trial_id,
    seed,
    settings,
):

    generator_config = GeneratorConfig(
        number_of_steps=NUMBER_OF_STEPS,
        number_of_solutions=NUMBER_OF_SOLUTIONS,
        seed=seed,
    )

    frames = generate_cost_frames(
        pattern,
        generator_config,
    )

    original = [
        frame.copy()
        for frame in frames
    ]

    frame_summary = summarize_frames(
        frames
    )

    trial_results = {}

    detailed_records = []

    # Rotate execution order to reduce systematic
    # timing bias between policy configurations.

    offset = trial_id % len(settings)

    ordered_settings = (
        settings[offset:]
        + settings[:offset]
    )

    for name, policy, threshold in ordered_settings:

        policy_config = PolicyConfig(
            improvement_threshold=threshold
        )

        start = perf_counter()

        records = evaluate_temporal_policy(
            frames,
            policy,
            policy_config,
        )

        runtime_ms = (
            perf_counter() - start
        ) * 1000.0

        validate_records(
            frames,
            records,
            threshold,
            policy,
        )

        summary = summarize_temporal_records(
            records
        )

        trial_results[name] = {
            "summary": summary,
            "records": records,
            "threshold": threshold,
            "runtime_ms": runtime_ms,
        }

        for record in records:

            row = record.to_dict()

            row.update({
                "pattern": pattern.value,
                "trial_id": trial_id,
                "seed": seed,
                "policy_id": name,
                "threshold": threshold,
            })

            detailed_records.append(row)

    assert frames == original

    baseline = trial_results[
        "always_best"
    ]

    zero_threshold = trial_results[
        "threshold_0"
    ]

    assert [
        record.selected_solution
        for record in baseline["records"]
    ] == [
        record.selected_solution
        for record in zero_threshold["records"]
    ]

    baseline_summary = baseline["summary"]

    trial_rows = []

    for name, _, threshold in settings:

        current = trial_results[name]

        summary = current["summary"]

        difference, reduction, outcome = (
            compare_switch_counts(
                baseline_summary[
                    "solution_changes"
                ],
                summary[
                    "solution_changes"
                ],
            )
        )

        assert math.isclose(
            summary["total_optimal_cost"],
            baseline_summary["total_optimal_cost"],
            rel_tol=1e-9,
            abs_tol=TOLERANCE,
        )

        relative_gaps = [
            record.relative_gap
            for record in current["records"]
            if record.relative_gap is not None
        ]

        row = {
            "pattern": pattern.value,

            "trial_id": trial_id,

            "seed": seed,

            "policy_id": name,

            "threshold": threshold,

            "steps": NUMBER_OF_STEPS,

            "transitions":
                NUMBER_OF_STEPS - 1,

            "solution_changes":
                summary["solution_changes"],

            "baseline_changes":
                baseline_summary[
                    "solution_changes"
                ],

            "switch_difference":
                difference,

            "switch_reduction_percent":
                reduction,

            "switch_outcome":
                outcome,

            "selected_cost":
                summary["total_selected_cost"],

            "optimal_cost":
                summary["total_optimal_cost"],

            "objective_gap":
                summary["total_objective_gap"],

            "relative_gap_percent":
                summary["relative_total_gap_percent"],

            "maximum_objective_gap":
                summary["maximum_objective_gap"],

            "maximum_step_gap_percent": (
                max(relative_gaps) * 100.0
                if relative_gaps else None
            ),

            "runtime_ms":
                current["runtime_ms"],

            "mean_temporal_change":
                frame_summary[
                    "mean_absolute_temporal_change"
                ],

            "validation_passed": True,
        }

        trial_rows.append(row)

    return trial_rows, detailed_records


def aggregate_group(group):

    total_changes = int(
        group["solution_changes"].sum()
    )

    baseline_changes = int(
        group["baseline_changes"].sum()
    )

    total_selected_cost = float(
        group["selected_cost"].sum()
    )

    total_optimal_cost = float(
        group["optimal_cost"].sum()
    )

    total_gap = float(
        group["objective_gap"].sum()
    )

    total_transitions = int(
        group["transitions"].sum()
    )

    return {
        "trials": int(len(group)),

        "total_solution_changes":
            total_changes,

        "baseline_solution_changes":
            baseline_changes,

        "mean_solution_changes": float(
            group["solution_changes"].mean()
        ),

        "solution_changes_std": float(
            group["solution_changes"].std(
                ddof=0
            )
        ),

        "switch_rate_percent": (
            100.0 * total_changes
            / total_transitions
            if total_transitions else 0.0
        ),

        "switch_reduction_percent": (
            100.0
            * (baseline_changes - total_changes)
            / baseline_changes
            if baseline_changes > 0 else None
        ),

        "total_selected_cost":
            total_selected_cost,

        "total_optimal_cost":
            total_optimal_cost,

        "total_objective_gap":
            total_gap,

        "pooled_relative_gap_percent": (
            100.0 * total_gap
            / total_optimal_cost
            if total_optimal_cost > 0
            else None
        ),

        "mean_trial_gap_percent": float(
            group["relative_gap_percent"].mean()
        ),

        "median_trial_gap_percent": float(
            group["relative_gap_percent"].median()
        ),

        "p95_trial_gap_percent": float(
            group["relative_gap_percent"].quantile(
                0.95
            )
        ),

        "maximum_trial_gap_percent": float(
            group["relative_gap_percent"].max()
        ),

        "maximum_step_gap_percent": float(
            group["maximum_step_gap_percent"].max()
        ),

        "mean_runtime_ms": float(
            group["runtime_ms"].mean()
        ),

        "median_runtime_ms": float(
            group["runtime_ms"].median()
        ),

        "wins": int(
            (group["switch_outcome"] == "win").sum()
        ),

        "ties": int(
            (group["switch_outcome"] == "tie").sum()
        ),

        "losses": int(
            (group["switch_outcome"] == "loss").sum()
        ),
    }


def create_aggregate_results(
    trial_results,
    settings,
):

    overall = []

    by_pattern = []

    for name, _, threshold in settings:

        group = trial_results[
            trial_results["policy_id"] == name
        ]

        summary = aggregate_group(group)

        summary.update({
            "policy_id": name,
            "threshold": threshold,
        })

        overall.append(summary)

        for pattern in CostPattern:

            pattern_group = group[
                group["pattern"] == pattern.value
            ]

            pattern_summary = aggregate_group(
                pattern_group
            )

            pattern_summary.update({
                "pattern": pattern.value,
                "policy_id": name,
                "threshold": threshold,
            })

            by_pattern.append(
                pattern_summary
            )

    return (
        pd.DataFrame(overall),
        pd.DataFrame(by_pattern),
    )


def identify_pareto_front(overall):

    candidates = overall.to_dict(
        orient="records"
    )

    front = []

    for current in candidates:

        dominated = False

        for other in candidates:

            if (
                current["policy_id"]
                == other["policy_id"]
            ):
                continue

            current_switches = current[
                "total_solution_changes"
            ]

            other_switches = other[
                "total_solution_changes"
            ]

            current_gap = current[
                "pooled_relative_gap_percent"
            ]

            other_gap = other[
                "pooled_relative_gap_percent"
            ]

            no_worse = (
                other_switches <= current_switches
                and other_gap <= current_gap + TOLERANCE
            )

            strictly_better = (
                other_switches < current_switches
                or other_gap < current_gap - TOLERANCE
            )

            if no_worse and strictly_better:

                dominated = True

                break

        if not dominated:

            front.append(
                current["policy_id"]
            )

    return front


def main():

    start_time = perf_counter()

    settings = create_policy_settings()

    rng = random.Random(MASTER_SEED)

    seeds = rng.sample(
        range(1, 2_000_000_000),
        TRIALS_PER_PATTERN,
    )

    trial_rows = []

    detailed_rows = []

    print("=" * 75)

    print(
        "LARGE-SCALE POLICY SENSITIVITY BENCHMARK"
    )

    print("=" * 75)

    print("Patterns:", len(CostPattern))

    print("Trials per pattern:", TRIALS_PER_PATTERN)

    print("Steps per trial:", NUMBER_OF_STEPS)

    print("Solutions per step:", NUMBER_OF_SOLUTIONS)

    print("Policy settings:", len(settings))

    print("Master seed:", MASTER_SEED)

    for pattern in CostPattern:

        print("\nPATTERN:", pattern.value)

        print("-" * 75)

        for trial_id, seed in enumerate(
            seeds,
            start=1,
        ):

            trials, details = evaluate_trial(
                pattern,
                trial_id,
                seed,
                settings,
            )

            trial_rows.extend(trials)

            detailed_rows.extend(details)

            if trial_id % 20 == 0:

                print(
                    f"Completed: "
                    f"{trial_id}/{TRIALS_PER_PATTERN}"
                )

        print("Pattern validation: PASSED")

    trials = pd.DataFrame(trial_rows)

    details = pd.DataFrame(detailed_rows)

    expected_problems = (
        len(CostPattern)
        * TRIALS_PER_PATTERN
    )

    expected_evaluations = (
        expected_problems
        * len(settings)
    )

    expected_records = (
        expected_evaluations
        * NUMBER_OF_STEPS
    )

    assert len(trials) == expected_evaluations

    assert len(details) == expected_records

    assert trials["validation_passed"].all()

    assert not trials.duplicated(
        subset=[
            "pattern",
            "trial_id",
            "policy_id",
        ]
    ).any()

    assert not details.duplicated(
        subset=[
            "pattern",
            "trial_id",
            "policy_id",
            "step",
        ]
    ).any()

    overall, by_pattern = (
        create_aggregate_results(
            trials,
            settings,
        )
    )

    assert len(overall) == len(settings)

    assert len(by_pattern) == (
        len(CostPattern) * len(settings)
    )

    for row in overall.to_dict(
        orient="records"
    ):

        assert (
            row["wins"]
            + row["ties"]
            + row["losses"]
            == expected_problems
        )

    pareto_front = identify_pareto_front(
        overall
    )

    print("\nOVERALL RESULTS")

    print("=" * 75)

    columns = [
        "policy_id",
        "total_solution_changes",
        "switch_reduction_percent",
        "pooled_relative_gap_percent",
        "maximum_trial_gap_percent",
        "wins",
        "ties",
        "losses",
    ]

    print(
        overall[columns].to_string(
            index=False,
            float_format=lambda x: f"{x:.6f}",
        )
    )

    print("\nPARETO FRONT:")

    for name in pareto_front:

        print(" -", name)

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    trials.to_csv(
        REPORT_DIR
        / "policy_sensitivity_trials.csv",
        index=False,
    )

    details.to_csv(
        REPORT_DIR
        / "policy_sensitivity_decisions.csv",
        index=False,
    )

    overall.to_csv(
        REPORT_DIR
        / "policy_sensitivity_overall.csv",
        index=False,
    )

    by_pattern.to_csv(
        REPORT_DIR
        / "policy_sensitivity_by_pattern.csv",
        index=False,
    )

    summary = {
        "experiment_type":
            "abstract_temporal_policy_sensitivity",

        "simulation_only": True,

        "master_seed": MASTER_SEED,

        "patterns": [
            pattern.value
            for pattern in CostPattern
        ],

        "trials_per_pattern":
            TRIALS_PER_PATTERN,

        "number_of_problems":
            expected_problems,

        "steps_per_problem":
            NUMBER_OF_STEPS,

        "solutions_per_step":
            NUMBER_OF_SOLUTIONS,

        "policy_settings":
            len(settings),

        "policy_evaluations":
            len(trials),

        "total_decision_records":
            len(details),

        "thresholds":
            THRESHOLDS,

        "zero_threshold_equivalence":
            True,

        "all_validation_checks_passed":
            True,

        "failed_policy_validations":
            0,

        "pareto_front":
            pareto_front,

        "overall_results":
            json.loads(
                overall.to_json(
                    orient="records"
                )
            ),

        "elapsed_seconds":
            perf_counter() - start_time,

        "benchmark_passed":
            True,
    }

    output_path = (
        REPORT_DIR
        / "policy_sensitivity_summary.json"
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

    print("\nFINAL VALIDATION")

    print("-" * 75)

    print("Problems:", expected_problems)

    print("Policy evaluations:", len(trials))

    print("Decision records:", len(details))

    print("Validation failures: 0")

    print("Zero threshold equivalence: PASSED")

    print(
        "Elapsed seconds:",
        f"{summary['elapsed_seconds']:.3f}",
    )

    print("Saved summary:", output_path)

    print("\nPolicy sensitivity benchmark: PASSED")


if __name__ == "__main__":
    main()