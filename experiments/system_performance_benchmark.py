import gc
import json
import math
import random
import statistics
import tracemalloc

from pathlib import Path
from time import perf_counter_ns

import pandas as pd
import numpy as np

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy

from src.advanced_temporal_policy import (
    evaluate_advanced_temporal_policy,
    summarize_advanced_records,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

SEED = 42
TRIALS = 10
REPETITIONS = 5
TOL = 1e-8

SIZES = {
    "small": (50, 5),
    "medium": (250, 20),
    "large": (1000, 100),
}

POLICIES = (
    ("always_best", SelectionPolicy.ALWAYS_BEST, 0.0),
    ("threshold_0pct", SelectionPolicy.THRESHOLD_BASED, 0.0),
    ("threshold_5pct", SelectionPolicy.THRESHOLD_BASED, 0.05),
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def generate_frames(steps, candidates, seed):

    rng = random.Random(seed)

    costs = {
        f"S{i + 1:03d}": rng.uniform(10, 30)
        for i in range(candidates)
    }

    frames = []

    for step in range(steps):

        frame = {}

        for name in costs:

            if step > 0:

                costs[name] = max(
                    1.0,
                    min(
                        100.0,
                        costs[name] + rng.gauss(0, 0.8),
                    ),
                )

            available = rng.random() >= 0.10

            frame[name] = (
                costs[name] if available else None
            )

        frames.append(frame)

    return frames


def execute_policy(frames, policy, threshold):

    return evaluate_advanced_temporal_policy(
        frames,
        policy=policy,
        config=PolicyConfig(
            improvement_threshold=threshold
        ),
    )


def validate_records(frames, records, threshold):

    require(
        len(frames) == len(records),
        "Invalid record count.",
    )

    previous = None

    for step, (frame, record) in enumerate(
        zip(frames, records, strict=True)
    ):

        require(
            record.step == step,
            "Invalid step number.",
        )

        require(
            record.previous_solution == previous,
            "Previous solution mismatch.",
        )

        feasible = {
            name: cost
            for name, cost in frame.items()
            if cost is not None
        }

        if not feasible:

            require(
                record.selected_solution is None
                and record.selected_cost is None,
                "Invalid unavailable solution.",
            )

        else:

            require(
                record.selected_solution in feasible,
                "Unavailable solution selected.",
            )

            optimum = min(feasible.values())

            selected = feasible[
                record.selected_solution
            ]

            require(
                math.isclose(
                    selected,
                    record.selected_cost,
                    abs_tol=TOL,
                ),
                "Selected cost mismatch.",
            )

            require(
                math.isclose(
                    optimum,
                    record.optimal_cost,
                    abs_tol=TOL,
                ),
                "Optimal cost mismatch.",
            )

            gap = selected - optimum

            require(
                gap >= -TOL,
                "Negative objective gap.",
            )

            require(
                math.isclose(
                    gap,
                    record.objective_gap,
                    abs_tol=TOL,
                ),
                "Objective gap mismatch.",
            )

            if threshold == 0 or previous not in feasible:

                require(
                    gap <= TOL,
                    "Expected optimal selection.",
                )

            else:

                if optimum > 0.0:
                    bound = threshold / (1 - threshold)
                    require(
                        gap / optimum <= bound + TOL,
                        "Objective gap bound exceeded.",
                    )
                else:
                    require(
                        abs(gap) <= TOL,
                        "Positive gap with zero optimal cost.",
                    )

        previous = record.selected_solution


def verify_previous_results():

    summary = json.loads(
        (
            REPORT_DIR
            / "integrated_simulation_summary.json"
        ).read_text(encoding="utf-8-sig")
    )

    require(
        summary["validation_passed"] is True,
        "Previous simulation validation failed.",
    )

    inputs = pd.read_csv(
        REPORT_DIR / "integrated_simulation_inputs.csv"
    )

    decisions = pd.read_csv(
        REPORT_DIR / "integrated_simulation_decisions.csv"
    )

    require(
        len(inputs) == 2310,
        "Invalid source input count.",
    )

    require(
        len(decisions) == 1386,
        "Invalid source decision count.",
    )

    checked = 0

    for keys, group in inputs.groupby(
        ["scenario_id", "weight_id"],
        sort=False,
    ):

        scenario_id, weight_id = keys

        frames = []

        for step, frame in group.groupby(
            "step", sort=True
        ):

            costs = {}

            for _, row in frame.iterrows():

                available = (
                    str(row["available"]).lower()
                    == "true"
                )

                costs[row["solution_id"]] = (
                    float(row["objective_value"])
                    if available
                    else None
                )

            frames.append(costs)

        for policy_id, policy, threshold in POLICIES:

            records = execute_policy(
                frames, policy, threshold
            )

            reference = decisions[
                (decisions["scenario_id"] == scenario_id)
                & (decisions["weight_id"] == weight_id)
                & (decisions["policy_id"] == policy_id)
            ].sort_values("step")

            require(
                len(records) == len(reference),
                "Replay length mismatch.",
            )

            expected = [
                None if pd.isna(value) else value
                for value in reference["selected_solution"]
            ]

            actual = [
                record.selected_solution
                for record in records
            ]

            require(
                actual == expected,
                "Replay decision mismatch.",
            )

            validate_records(
                frames, records, threshold
            )

            checked += len(records)

    require(
        checked == 1386,
        "Unexpected replay count.",
    )

    return checked


def measure_runtime(frames, policy, threshold):

    start = perf_counter_ns()

    records = execute_policy(
        frames, policy, threshold
    )

    elapsed_ms = (
        perf_counter_ns() - start
    ) / 1_000_000

    return elapsed_ms, records


def measure_memory(frames, policy, threshold):

    gc.collect()

    tracemalloc.start()

    try:

        records = execute_policy(
            frames, policy, threshold
        )

        _, peak = tracemalloc.get_traced_memory()

    finally:

        tracemalloc.stop()

    return peak / 1024, records


def summarize_results(trials):

    rows = []

    for keys, group in trials.groupby(
        ["size", "policy_id"],
        sort=False,
    ):

        size, policy_id = keys

        rows.append({
            "size": size,
            "policy_id": policy_id,

            "trials": len(group),

            "steps": int(group["steps"].iloc[0]),

            "candidates": int(
                group["candidates"].iloc[0]
            ),

            "mean_runtime_ms": float(
                group["median_runtime_ms"].mean()
            ),

            "median_runtime_ms": float(
                group["median_runtime_ms"].median()
            ),

            "p95_trial_median_runtime_ms": float(
                group["median_runtime_ms"].quantile(0.95)
            ),

            "mean_peak_python_memory_kib": float(
                group["peak_python_memory_kib"].mean()
            ),

            "maximum_peak_python_memory_kib": float(
                group["peak_python_memory_kib"].max()
            ),

            "mean_decisions_per_second": float(
                group["decisions_per_second"].mean()
            ),

            "total_switches": int(
                group["total_switches"].sum()
            ),

            "total_objective_gap": float(
                group["total_objective_gap"].sum()
            ),

            "validation_failures": 0,
        })

    return pd.DataFrame(rows)


def main():

    print("=" * 75)
    print("M3.4.3 - SYSTEM PERFORMANCE BENCHMARK")
    print("=" * 75)

    replay_count = verify_previous_results()

    print(
        f"Previous decision replay: "
        f"{replay_count} | PASS"
    )

    trial_rows = []
    timing_rows = []

    equivalence_checks = 0

    for size_index, (size, dimensions) in enumerate(
        SIZES.items()
    ):

        steps, candidates = dimensions

        print(f"\nSize: {size}")
        print(f"Steps: {steps}")
        print(f"Candidates: {candidates}")

        for trial_id in range(1, TRIALS + 1):

            seed = (
                SEED
                + size_index * 10000
                + trial_id
            )

            frames = generate_frames(
                steps, candidates, seed
            )

            references = {}
            timings = {}

            # Warm-up and reference validation.
            for policy_id, policy, threshold in POLICIES:

                records = execute_policy(
                    frames, policy, threshold
                )

                validate_records(
                    frames, records, threshold
                )

                references[policy_id] = records

                timings[policy_id] = []

            require(
                [
                    r.selected_solution
                    for r in references["always_best"]
                ]
                ==
                [
                    r.selected_solution
                    for r in references["threshold_0pct"]
                ],
                "Zero-threshold equivalence failed.",
            )

            equivalence_checks += 1

            # Rotate policy order to reduce order bias.
            for repetition in range(REPETITIONS):

                offset = (
                    trial_id + repetition
                ) % len(POLICIES)

                order = (
                    POLICIES[offset:]
                    + POLICIES[:offset]
                )

                for policy_id, policy, threshold in order:

                    elapsed, records = measure_runtime(
                        frames, policy, threshold
                    )

                    require(
                        elapsed > 0,
                        "Invalid runtime measurement.",
                    )

                    require(
                        records == references[policy_id],
                        "Runtime replay mismatch.",
                    )

                    timings[policy_id].append(
                        elapsed
                    )

                    timing_rows.append({
                        "size": size,
                        "trial_id": trial_id,
                        "seed": seed,
                        "policy_id": policy_id,
                        "repetition": repetition + 1,
                        "runtime_ms": elapsed,
                    })

            # Memory measurement is separate.
            for policy_id, policy, threshold in POLICIES:

                peak, records = measure_memory(
                    frames, policy, threshold
                )

                require(
                    records == references[policy_id],
                    "Memory replay mismatch.",
                )

                summary = summarize_advanced_records(
                    records
                )

                median_ms = statistics.median(
                    timings[policy_id]
                )

                trial_rows.append({
                    "size": size,
                    "trial_id": trial_id,
                    "seed": seed,
                    "policy_id": policy_id,
                    "threshold": threshold,
                    "steps": steps,
                    "candidates": candidates,

                    "median_runtime_ms": median_ms,

                    "minimum_runtime_ms": min(
                        timings[policy_id]
                    ),

                    "maximum_runtime_ms": max(
                        timings[policy_id]
                    ),

                    "p95_repetition_runtime_ms": float(
                        np.quantile(
                            timings[policy_id], 0.95
                        )
                    ),

                    "peak_python_memory_kib": peak,

                    "decisions_per_second":
                        steps * 1000 / median_ms,

                    "total_switches":
                        summary["total_switches"],

                    "voluntary_switches":
                        summary["voluntary_switches"],

                    "forced_switches":
                        summary["forced_switches"],

                    "available_steps":
                        summary["available_steps"],

                    "total_selected_cost":
                        summary["total_selected_cost"],

                    "total_optimal_cost":
                        summary["total_optimal_cost"],

                    "total_objective_gap":
                        summary["total_objective_gap"],

                    "validation_passed": True,
                })

            print(
                f"  Trial {trial_id}/{TRIALS} | PASS"
            )

    trials = pd.DataFrame(trial_rows)
    timings = pd.DataFrame(timing_rows)

    overall = summarize_results(trials)

    require(len(trials) == 90, "Invalid trial count.")
    require(len(timings) == 450, "Invalid timing count.")
    require(len(overall) == 9, "Invalid summary count.")

    require(
        equivalence_checks == 30,
        "Invalid equivalence count.",
    )

    require(
        trials["validation_passed"].all(),
        "Validation failure detected.",
    )

    require(
        not timings.duplicated([
            "size",
            "trial_id",
            "policy_id",
            "repetition",
        ]).any(),
        "Duplicate timing records.",
    )

    REPORT_DIR.mkdir(
        parents=True, exist_ok=True
    )

    outputs = {
        "system_performance_trials.csv": trials,
        "system_performance_timings.csv": timings,
        "system_performance_overall.csv": overall,
    }

    for name, table in outputs.items():

        table.to_csv(
            REPORT_DIR / name,
            index=False,
        )

        print(
            f"Saved: {name} | rows={len(table)}"
        )

    summary = {
        "stage": "M3.4.3",
        "simulation_only": True,

        "experiment_type":
            "abstract_policy_runtime_memory_benchmark",

        "master_seed": SEED,
        "number_of_sizes": len(SIZES),
        "trials_per_size": TRIALS,
        "number_of_problems": 30,
        "number_of_policies": len(POLICIES),

        "runtime_repetitions": REPETITIONS,
        "policy_trial_evaluations": len(trials),
        "timed_runs": len(timings),
        "memory_measurements": len(trials),
        "warmup_runs": len(trials),

        "previous_decisions_replayed": replay_count,

        "zero_threshold_equivalence_checks":
            equivalence_checks,

        "memory_method": "tracemalloc",
        "memory_unit": "KiB",

        "memory_measured_separately": True,
        "input_generation_included_in_timing": False,
        "validation_included_in_timing": False,
        "file_io_included_in_timing": False,

        "network_integration_tested": False,
        "vehicle_movement_simulated": False,
        "statistical_significance_tested": False,

        "validation_failures": 0,
        "benchmark_passed": True,
    }

    output = (
        REPORT_DIR
        / "system_performance_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nPERFORMANCE RESULTS")
    print(overall.to_string(index=False))

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nSystem performance benchmark: PASSED")


if __name__ == "__main__":
    main()