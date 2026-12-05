import json
import math
import random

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

MASTER_SEED = 42
TRIALS_PER_PATTERN = 100
STEPS = 50
NUMBER_OF_SOLUTIONS = 5

TOLERANCE = 1e-8

PATTERNS = (
    "always_available",
    "independent_availability",
    "persistent_unavailability",
    "global_interruption",
)

THRESHOLDS = (
    0.0,
    0.01,
    0.025,
    0.05,
    0.10,
    0.15,
    0.20,
)

SOLUTION_IDS = tuple(
    f"S{i + 1}"
    for i in range(NUMBER_OF_SOLUTIONS)
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def create_cost_frames(seed):

    rng = random.Random(seed)

    costs = {
        solution: rng.uniform(10, 20)
        for solution in SOLUTION_IDS
    }

    frames = []

    for step in range(STEPS):

        if step > 0:

            for solution in SOLUTION_IDS:

                change = rng.gauss(0, 0.8)

                costs[solution] = min(
                    100.0,
                    max(
                        1.0,
                        costs[solution] + change,
                    ),
                )

        frames.append(costs.copy())

    return frames


def apply_availability_pattern(
    cost_frames,
    pattern,
    seed,
):

    if pattern not in PATTERNS:

        raise ValueError(
            f"Unknown pattern: {pattern}"
        )

    rng = random.Random(seed)

    states = {
        solution: True
        for solution in SOLUTION_IDS
    }

    frames = []

    for step, costs in enumerate(cost_frames):

        frame = {}

        for solution in SOLUTION_IDS:

            if pattern == "always_available":

                available = True

            elif pattern == "independent_availability":

                available = (
                    rng.random() >= 0.15
                )

            elif pattern == "persistent_unavailability":

                if states[solution]:

                    if rng.random() < 0.08:
                        states[solution] = False

                else:

                    if rng.random() < 0.25:
                        states[solution] = True

                available = states[solution]

            else:

                interruption = (
                    step % 15 in (10, 11)
                )

                available = (
                    not interruption
                    and rng.random() >= 0.05
                )

            frame[solution] = (
                costs[solution]
                if available
                else None
            )

        frames.append(frame)

    return frames


def policy_definitions():

    definitions = [
        (
            "always_best",
            SelectionPolicy.ALWAYS_BEST,
            0.0,
        )
    ]

    for threshold in THRESHOLDS:

        policy_id = (
            f"threshold_{threshold * 100:g}pct"
        )

        definitions.append((
            policy_id,
            SelectionPolicy.THRESHOLD_BASED,
            threshold,
        ))

    return definitions


def validate_records(
    frames,
    records,
    policy,
    threshold,
):

    require(
        len(frames) == len(records),
        "Record count mismatch.",
    )

    previous = None
    maximum_relative_gap = 0.0

    for step, (frame, record) in enumerate(
        zip(frames, records)
    ):

        require(
            record.step == step,
            "Invalid step.",
        )

        require(
            record.previous_solution == previous,
            "Previous solution mismatch.",
        )

        feasible = {
            key: value
            for key, value in frame.items()
            if value is not None
        }

        require(
            record.feasible_candidates == len(feasible),
            "Feasible candidate count mismatch.",
        )

        if not feasible:

            require(
                record.selected_solution is None,
                "Selected unavailable solution.",
            )

            require(
                record.selected_cost is None
                and record.optimal_cost is None
                and record.objective_gap is None
                and record.relative_gap is None,
                "Invalid unavailable-state metrics.",
            )

            expected_event = (
                "solution_loss"
                if previous is not None
                else "unavailable"
            )

            require(
                record.event == expected_event,
                "Incorrect unavailable-state event.",
            )

        else:

            optimum = min(feasible.values())

            require(
                record.selected_solution in feasible,
                "Selected solution is not feasible.",
            )

            selected_cost = feasible[
                record.selected_solution
            ]

            require(
                math.isclose(
                    record.selected_cost,
                    selected_cost,
                    abs_tol=TOLERANCE,
                ),
                "Selected cost mismatch.",
            )

            require(
                math.isclose(
                    record.optimal_cost,
                    optimum,
                    abs_tol=TOLERANCE,
                ),
                "Optimal cost mismatch.",
            )

            expected_gap = (
                selected_cost - optimum
            )

            require(
                expected_gap >= -TOLERANCE,
                "Negative objective gap.",
            )

            require(
                math.isclose(
                    record.objective_gap,
                    expected_gap,
                    abs_tol=TOLERANCE,
                ),
                "Objective gap mismatch.",
            )

            relative_gap = (
                expected_gap / optimum
            )

            require(
                math.isclose(
                    record.relative_gap,
                    relative_gap,
                    abs_tol=TOLERANCE,
                ),
                "Relative gap mismatch.",
            )

            maximum_relative_gap = max(
                maximum_relative_gap,
                relative_gap,
            )

            if step == 0:

                expected_event = "initial_selection"

            elif previous is None:

                expected_event = "solution_recovery"

            elif previous not in feasible:

                expected_event = "forced_switch"

            elif previous == record.selected_solution:

                expected_event = "retained"

            else:

                expected_event = "voluntary_switch"

            require(
                record.event == expected_event,
                "Incorrect event classification.",
            )

            if (
                policy == SelectionPolicy.ALWAYS_BEST
                or previous not in feasible
            ):

                require(
                    expected_gap <= TOLERANCE,
                    "Expected optimal selection.",
                )

            elif policy == SelectionPolicy.THRESHOLD_BASED:

                previous_cost = feasible[previous]

                improvement = (
                    (previous_cost - optimum)
                    / previous_cost
                )

                if record.selected_solution == previous:

                    require(
                        improvement <= threshold + TOLERANCE,
                        "Retention threshold violated.",
                    )

                else:

                    require(
                        expected_gap <= TOLERANCE,
                        "Changed solution is not optimal.",
                    )

                    require(
                        improvement + TOLERANCE >= threshold,
                        "Insufficient improvement.",
                    )

            if policy == SelectionPolicy.THRESHOLD_BASED:

                theoretical_bound = (
                    threshold / (1.0 - threshold)
                )

                require(
                    relative_gap
                    <= theoretical_bound + TOLERANCE,
                    "Theoretical gap bound violated.",
                )

        expected_changed = (
            step > 0
            and previous != record.selected_solution
        )

        require(
            record.changed == expected_changed,
            "State-change flag mismatch.",
        )

        previous = record.selected_solution

    return maximum_relative_gap * 100.0


def evaluate_trial(
    frames,
    pattern,
    trial_id,
    seed,
):

    trial_rows = []

    baseline_records = None
    baseline_summary = None

    decision_count = 0

    for policy_id, policy, threshold in policy_definitions():

        config = PolicyConfig(
            improvement_threshold=threshold
        )

        records = evaluate_advanced_temporal_policy(
            frames,
            policy=policy,
            config=config,
        )

        maximum_step_gap = validate_records(
            frames,
            records,
            policy,
            threshold,
        )

        summary = summarize_advanced_records(
            records
        )

        require(
            sum(summary["event_counts"].values()) == STEPS,
            "Event accounting mismatch.",
        )

        if policy_id == "always_best":

            baseline_records = records
            baseline_summary = summary

        require(
            summary["available_steps"]
            == baseline_summary["available_steps"],
            "Policy availability mismatch.",
        )

        require(
            summary["solution_losses"]
            == baseline_summary["solution_losses"],
            "Solution loss count mismatch.",
        )

        require(
            summary["solution_recoveries"]
            == baseline_summary["solution_recoveries"],
            "Solution recovery count mismatch.",
        )

        if policy_id == "threshold_0pct":

            require(
                [
                    record.selected_solution
                    for record in records
                ]
                ==
                [
                    record.selected_solution
                    for record in baseline_records
                ],
                "Zero-threshold equivalence failed.",
            )

        baseline_switches = baseline_summary[
            "total_switches"
        ]

        candidate_switches = summary[
            "total_switches"
        ]

        switch_difference = (
            baseline_switches
            - candidate_switches
        )

        if switch_difference > 0:
            outcome = "win"

        elif switch_difference < 0:
            outcome = "loss"

        else:
            outcome = "tie"

        reduction = (
            100.0
            * switch_difference
            / baseline_switches

            if baseline_switches > 0
            else None
        )

        row = {
            key: value
            for key, value in summary.items()
            if key != "event_counts"
        }

        row.update({
            "pattern": pattern,
            "trial_id": trial_id,
            "seed": seed,
            "policy_id": policy_id,
            "threshold": threshold,

            "baseline_switches":
                baseline_switches,

            "switch_difference":
                switch_difference,

            "switch_reduction_percent":
                reduction,

            "switch_outcome":
                outcome,

            "maximum_step_gap_percent":
                maximum_step_gap,

            "validation_passed":
                True,
        })

        trial_rows.append(row)

        decision_count += len(records)

    return trial_rows, decision_count


def summarize_group(group):

    total_switches = int(
        group["total_switches"].sum()
    )

    baseline_switches = int(
        group["baseline_switches"].sum()
    )

    selected_cost = float(
        group["total_selected_cost"].sum()
    )

    optimal_cost = float(
        group["total_optimal_cost"].sum()
    )

    objective_gap = float(
        group["total_objective_gap"].sum()
    )

    comparable_transitions = int(
        group["comparable_transitions"].sum()
    )

    total_steps = int(
        group["total_steps"].sum()
    )

    available_steps = int(
        group["available_steps"].sum()
    )

    return {
        "trials": len(group),

        "total_steps": total_steps,

        "available_steps": available_steps,

        "availability_percent":
            100.0 * available_steps / total_steps,

        "total_switches": total_switches,

        "baseline_switches": baseline_switches,

        "voluntary_switches": int(
            group["voluntary_switches"].sum()
        ),

        "forced_switches": int(
            group["forced_switches"].sum()
        ),

        "solution_losses": int(
            group["solution_losses"].sum()
        ),

        "solution_recoveries": int(
            group["solution_recoveries"].sum()
        ),

        "mean_switches": float(
            group["total_switches"].mean()
        ),

        "switch_rate_percent": (
            100.0
            * total_switches
            / comparable_transitions
            if comparable_transitions > 0
            else None
        ),

        "switch_reduction_percent": (
            100.0
            * (baseline_switches - total_switches)
            / baseline_switches
            if baseline_switches > 0
            else None
        ),

        "total_selected_cost": selected_cost,

        "total_optimal_cost": optimal_cost,

        "total_objective_gap": objective_gap,

        "pooled_relative_gap_percent": (
            100.0 * objective_gap / optimal_cost
            if optimal_cost > 0
            else None
        ),

        "mean_trial_gap_percent": float(
            group["relative_total_gap_percent"].mean()
        ),

        "p95_trial_gap_percent": float(
            group["relative_total_gap_percent"].quantile(0.95)
        ),

        "maximum_trial_gap_percent": float(
            group["relative_total_gap_percent"].max()
        ),

        "maximum_step_gap_percent": float(
            group["maximum_step_gap_percent"].max()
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

        "validation_failures": int(
            (~group["validation_passed"]).sum()
        ),
    }


def aggregate_results(frame, columns):

    rows = []

    for keys, group in frame.groupby(
        columns,
        sort=False,
    ):

        if not isinstance(keys, tuple):
            keys = (keys,)

        row = dict(zip(columns, keys))

        row.update(
            summarize_group(group)
        )

        rows.append(row)

    return pd.DataFrame(rows)


def main():

    print("=" * 75)
    print("M3.2.3 - ADVANCED POLICY BENCHMARK")
    print("=" * 75)

    seed_rng = random.Random(MASTER_SEED)

    seeds = [
        seed_rng.randrange(1, 2**31)
        for _ in range(TRIALS_PER_PATTERN)
    ]

    trial_rows = []
    input_rows = []

    total_decision_records = 0

    for pattern_index, pattern in enumerate(PATTERNS):

        print(f"\nPattern: {pattern}")

        for trial_id, seed in enumerate(
            seeds,
            start=1,
        ):

            cost_frames = create_cost_frames(seed)

            frames = apply_availability_pattern(
                cost_frames,
                pattern,
                seed + 1000003 * (pattern_index + 1),
            )

            rows, decisions = evaluate_trial(
                frames,
                pattern,
                trial_id,
                seed,
            )

            trial_rows.extend(rows)

            total_decision_records += decisions

            for step, frame in enumerate(frames):

                row = {
                    "pattern": pattern,
                    "trial_id": trial_id,
                    "seed": seed,
                    "step": step,
                }

                row.update(frame)

                input_rows.append(row)

            if trial_id % 25 == 0:

                print(
                    f"  Trials: {trial_id}/"
                    f"{TRIALS_PER_PATTERN} | PASS"
                )

    trials = pd.DataFrame(trial_rows)

    inputs = pd.DataFrame(input_rows)

    require(
        len(trials) == 3200,
        "Unexpected policy evaluation count.",
    )

    require(
        len(inputs) == 20000,
        "Unexpected input frame count.",
    )

    require(
        total_decision_records == 160000,
        "Unexpected decision count.",
    )

    require(
        not trials.duplicated([
            "pattern",
            "trial_id",
            "policy_id",
        ]).any(),
        "Duplicate policy evaluations.",
    )

    require(
        trials["validation_passed"].all(),
        "Validation failure detected.",
    )

    overall = aggregate_results(
        trials,
        ["policy_id", "threshold"],
    )

    by_pattern = aggregate_results(
        trials,
        ["pattern", "policy_id", "threshold"],
    )

    require(
        len(overall) == 8,
        "Unexpected overall summary size.",
    )

    require(
        len(by_pattern) == 32,
        "Unexpected pattern summary size.",
    )

    require(
        (
            overall["wins"]
            + overall["ties"]
            + overall["losses"]
            == 400
        ).all(),
        "Invalid paired outcome counts.",
    )

    zero_threshold = overall[
        overall["policy_id"] == "threshold_0pct"
    ].iloc[0]

    require(
        zero_threshold["ties"] == 400,
        "Zero threshold equivalence failed.",
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    outputs = {
        "advanced_policy_benchmark_trials.csv":
            trials,

        "advanced_policy_benchmark_inputs.csv":
            inputs,

        "advanced_policy_benchmark_overall.csv":
            overall,

        "advanced_policy_benchmark_by_pattern.csv":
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

    summary = {
        "stage": "M3.2.3",

        "simulation_only": True,

        "experiment_type":
            "abstract_availability_policy_benchmark",

        "master_seed": MASTER_SEED,

        "number_of_patterns": len(PATTERNS),

        "trials_per_pattern": TRIALS_PER_PATTERN,

        "number_of_problems": 400,

        "steps_per_problem": STEPS,

        "candidates_per_frame": NUMBER_OF_SOLUTIONS,

        "number_of_policies": 8,

        "policy_evaluations": len(trials),

        "input_frames": len(inputs),

        "total_decision_records": total_decision_records,

        "overall_summary_rows": len(overall),

        "pattern_summary_rows": len(by_pattern),

        "zero_threshold_equivalence": True,

        "all_validation_checks_passed": True,

        "validation_failures": 0,

        "network_integration_tested": False,

        "vehicle_movement_simulated": False,

        "statistical_significance_tested": False,

        "benchmark_passed": True,
    }

    output = (
        REPORT_DIR
        / "advanced_policy_benchmark_summary.json"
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

    display_columns = [
        "policy_id",
        "total_switches",
        "voluntary_switches",
        "forced_switches",
        "switch_reduction_percent",
        "pooled_relative_gap_percent",
        "wins",
        "ties",
        "losses",
    ]

    print("\nOVERALL RESULTS")

    print(
        overall[display_columns].to_string(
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

    print("\nAdvanced policy benchmark: PASSED")


if __name__ == "__main__":
    main()