import json
import math
import random
from pathlib import Path

import pandas as pd

from src.weight_analysis import (
    generate_weight_combinations,
)

from src.multi_objective_evaluation import (
    ObjectiveCandidate,
    find_pareto_front,
    evaluate_weighted_candidates,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

MASTER_SEED = 42
TRIALS = 100
CANDIDATES = 20
TOL = 1e-8

PATTERNS = (
    "independent",
    "positive_correlation",
    "convex_tradeoff",
    "concave_tradeoff",
)

DIVISIONS = (10, 20, 100)

WEIGHT_GRIDS = {
    n: generate_weight_combinations(n)
    for n in DIVISIONS
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def generate_problem(pattern, seed):

    rng = random.Random(seed)
    candidates = []

    for i in range(CANDIDATES):

        t = rng.uniform(0, 1)

        if pattern == "independent":

            distance = rng.uniform(1, 20)
            risk = rng.uniform(1, 20)

        elif pattern == "positive_correlation":

            distance = 1 + 19 * t

            risk = max(
                0.1,
                distance + rng.gauss(0, 2),
            )

        elif pattern == "convex_tradeoff":

            distance = 1 + 19 * t
            risk = 1 + 19 * (1 - t) ** 2

        elif pattern == "concave_tradeoff":

            distance = 1 + 19 * t
            risk = 1 + 19 * math.sqrt(1 - t)

        else:
            raise ValueError("Unknown pattern.")

        candidates.append(
            ObjectiveCandidate(
                solution_id=f"S{i + 1:02d}",
                distance_value=distance,
                risk_value=risk,
            )
        )

    return tuple(candidates)


def independent_pareto_ids(candidates):

    return {
        current.solution_id

        for current in candidates

        if not any(
            other.distance_value
            <= current.distance_value

            and other.risk_value
            <= current.risk_value

            and (
                other.distance_value
                < current.distance_value

                or other.risk_value
                < current.risk_value
            )

            for other in candidates
        )
    }


def evaluate_problem(
    candidates,
    pattern,
    trial_id,
    seed,
):

    front = find_pareto_front(candidates)

    pareto_ids = {
        item.solution_id for item in front
    }

    require(
        pareto_ids == independent_pareto_ids(candidates),
        "Pareto verification failed.",
    )

    candidate_map = {
        item.solution_id: item
        for item in candidates
    }

    trial_rows = []
    evaluation_rows = []

    discovered_by_grid = {}

    for divisions, grid in WEIGHT_GRIDS.items():

        selected_ids = set()
        optimal_ids = set()

        previous = None
        changes = 0
        maximum_error = 0.0
        tie_cases = 0

        previous_distance = None
        previous_risk = None

        for weights in grid:

            result = evaluate_weighted_candidates(
                candidates,
                weights,
            )

            reference_costs = {
                item.solution_id: (
                    weights.distance_weight
                    * item.distance_value

                    + weights.risk_weight
                    * item.risk_value
                )

                for item in candidates
            }

            reference = min(reference_costs.values())

            error = abs(
                result.objective_value - reference
            )

            maximum_error = max(
                maximum_error, error
            )

            require(
                error <= TOL,
                "Objective verification failed.",
            )

            require(
                result.selected_solution in pareto_ids,
                "Selected solution is dominated.",
            )

            expected_optimal_ids = {
                solution_id

                for solution_id, cost
                in reference_costs.items()

                if math.isclose(
                    cost,
                    reference,
                    rel_tol=0.0,
                    abs_tol=1e-10,
                )
            }

            require(
                set(result.optimal_solution_ids)
                == expected_optimal_ids,
                "Optimal solution set mismatch.",
            )

            selected = candidate_map[
                result.selected_solution
            ]

            require(
                math.isclose(
                    selected.distance_value,
                    result.distance_value,
                    abs_tol=TOL,
                ),
                "Distance value mismatch.",
            )

            require(
                math.isclose(
                    selected.risk_value,
                    result.risk_value,
                    abs_tol=TOL,
                ),
                "Risk value mismatch.",
            )

            if previous_distance is not None:

                require(
                    result.distance_value
                    <= previous_distance + TOL,
                    "Distance monotonicity failed.",
                )

                require(
                    result.risk_value
                    >= previous_risk - TOL,
                    "Risk monotonicity failed.",
                )

            previous_distance = result.distance_value
            previous_risk = result.risk_value

            changed = (
                previous is not None
                and previous != result.selected_solution
            )

            changes += int(changed)

            previous = result.selected_solution

            selected_ids.add(
                result.selected_solution
            )

            optimal_ids.update(
                result.optimal_solution_ids
            )

            tie_cases += int(
                len(result.optimal_solution_ids) > 1
            )

            row = result.to_dict()

            row.update({
                "pattern": pattern,
                "trial_id": trial_id,
                "seed": seed,
                "divisions": divisions,
                "grid_size": len(grid),
                "reference_objective": reference,
                "objective_error": error,
                "selection_changed": changed,
                "validation_passed": True,
            })

            evaluation_rows.append(row)

        covered = pareto_ids & optimal_ids

        discovered_by_grid[divisions] = covered

        trial_rows.append({
            "pattern": pattern,
            "trial_id": trial_id,
            "seed": seed,
            "divisions": divisions,
            "grid_size": len(grid),

            "number_of_candidates": len(candidates),
            "pareto_points": len(pareto_ids),

            "distinct_selected_solutions":
                len(selected_ids),

            "pareto_points_found":
                len(covered),

            "pareto_points_missed":
                len(pareto_ids - covered),

            "coverage_percent": (
                100.0 * len(covered)
                / len(pareto_ids)
            ),

            "selection_changes": changes,
            "tie_cases": tie_cases,
            "maximum_objective_error": maximum_error,
            "validation_passed": True,
        })

    require(
        discovered_by_grid[10]
        <= discovered_by_grid[20],
        "Nested grid coverage failed: 10 to 20.",
    )

    require(
        discovered_by_grid[20]
        <= discovered_by_grid[100],
        "Nested grid coverage failed: 20 to 100.",
    )

    candidate_rows = []

    for item in candidates:

        row = {
            "pattern": pattern,
            "trial_id": trial_id,
            "seed": seed,

            "solution_id": item.solution_id,
            "distance_value": item.distance_value,
            "risk_value": item.risk_value,

            "pareto_efficient":
                item.solution_id in pareto_ids,
        }

        for divisions in DIVISIONS:

            row[f"covered_grid_{divisions + 1}"] = (
                item.solution_id
                in discovered_by_grid[divisions]
            )

        candidate_rows.append(row)

    return (
        trial_rows,
        evaluation_rows,
        candidate_rows,
    )


def summarize_group(group):

    total_pareto = int(
        group["pareto_points"].sum()
    )

    total_found = int(
        group["pareto_points_found"].sum()
    )

    return {
        "problems": len(group),

        "total_pareto_points": total_pareto,

        "total_pareto_points_found": total_found,

        "total_pareto_points_missed":
            total_pareto - total_found,

        "pooled_coverage_percent": (
            100.0 * total_found / total_pareto
        ),

        "mean_coverage_percent":
            float(group["coverage_percent"].mean()),

        "median_coverage_percent":
            float(group["coverage_percent"].median()),

        "minimum_coverage_percent":
            float(group["coverage_percent"].min()),

        "fully_covered_problems": int(
            (group["pareto_points_missed"] == 0).sum()
        ),

        "mean_selection_changes":
            float(group["selection_changes"].mean()),

        "mean_distinct_selected_solutions":
            float(
                group[
                    "distinct_selected_solutions"
                ].mean()
            ),

        "maximum_objective_error":
            float(
                group["maximum_objective_error"].max()
            ),

        "validation_failures":
            int((~group["validation_passed"]).sum()),
    }


def aggregate(frame, columns):

    rows = []

    for keys, group in frame.groupby(
        columns, sort=False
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
    print("M3.3.3 - WEIGHT SENSITIVITY BENCHMARK")
    print("=" * 75)

    rng = random.Random(MASTER_SEED)

    seeds = rng.sample(
        range(1, 2**31),
        TRIALS,
    )

    all_trials = []
    all_evaluations = []
    all_candidates = []

    for pattern in PATTERNS:

        print(f"\nPattern: {pattern}")

        for trial_id, seed in enumerate(
            seeds, start=1
        ):

            candidates = generate_problem(
                pattern, seed
            )

            trials, evaluations, points = evaluate_problem(
                candidates,
                pattern,
                trial_id,
                seed,
            )

            all_trials.extend(trials)
            all_evaluations.extend(evaluations)
            all_candidates.extend(points)

            if trial_id % 25 == 0:

                print(
                    f"  Trials: {trial_id}/{TRIALS}"
                    " | PASS"
                )

    trials = pd.DataFrame(all_trials)

    evaluations = pd.DataFrame(
        all_evaluations
    )

    candidates = pd.DataFrame(
        all_candidates
    )

    require(
        len(trials) == 1200,
        "Unexpected trial count.",
    )

    require(
        len(evaluations) == 53200,
        "Unexpected evaluation count.",
    )

    require(
        len(candidates) == 8000,
        "Unexpected candidate count.",
    )

    require(
        not evaluations.duplicated([
            "pattern",
            "trial_id",
            "divisions",
            "weight_id",
        ]).any(),
        "Duplicate evaluations.",
    )

    require(
        not trials.duplicated([
            "pattern",
            "trial_id",
            "divisions",
        ]).any(),
        "Duplicate trial records.",
    )

    require(
        evaluations["validation_passed"].all(),
        "Evaluation failure.",
    )

    require(
        evaluations["pareto_efficient"].all(),
        "Dominated selection found.",
    )

    overall = aggregate(
        trials,
        ["divisions", "grid_size"],
    )

    by_pattern = aggregate(
        trials,
        ["pattern", "divisions", "grid_size"],
    )

    require(
        len(overall) == 3,
        "Invalid overall summary count.",
    )

    require(
        len(by_pattern) == 12,
        "Invalid pattern summary count.",
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    outputs = {
        "weight_benchmark_trials.csv":
            trials,

        "weight_benchmark_evaluations.csv":
            evaluations,

        "weight_benchmark_candidates.csv":
            candidates,

        "weight_benchmark_overall.csv":
            overall,

        "weight_benchmark_by_pattern.csv":
            by_pattern,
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
        "stage": "M3.3.3",
        "simulation_only": True,

        "experiment_type":
            "abstract_weight_sensitivity_benchmark",

        "master_seed": MASTER_SEED,

        "number_of_patterns": len(PATTERNS),
        "trials_per_pattern": TRIALS,
        "number_of_problems": 400,

        "candidates_per_problem": CANDIDATES,
        "total_candidate_records": len(candidates),

        "weight_grid_sizes": [11, 21, 101],

        "problem_grid_evaluations": len(trials),

        "total_weight_evaluations":
            len(evaluations),

        "overall_summary_rows": len(overall),
        "pattern_summary_rows": len(by_pattern),

        "maximum_objective_error": float(
            evaluations["objective_error"].max()
        ),

        "nested_grid_coverage_checks": 800,

        "all_nested_grid_checks_passed": True,

        "all_selected_solutions_pareto_efficient":
            bool(evaluations["pareto_efficient"].all()),

        "validation_failures": 0,

        "network_integration_tested": False,

        "statistical_significance_tested": False,

        "benchmark_passed": True,
    }

    path = (
        REPORT_DIR
        / "weight_benchmark_summary.json"
    )

    path.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    columns = [
        "grid_size",
        "total_pareto_points",
        "total_pareto_points_found",
        "pooled_coverage_percent",
        "fully_covered_problems",
    ]

    print("\nOVERALL RESULTS")

    print(
        overall[columns].to_string(index=False)
    )

    print("\nRESULTS BY PATTERN")

    print(
        by_pattern[
            ["pattern"] + columns
        ].to_string(index=False)
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(summary, indent=4)
    )

    print("\nWeight sensitivity benchmark: PASSED")


if __name__ == "__main__":
    main()