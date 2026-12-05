import json
import math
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

TOL = 1e-9


def require(condition, message):

    if not condition:
        raise ValueError(message)


def create_problems():

    definitions = {
        "balanced_tradeoff": [
            ("A", 10, 8),
            ("B", 14, 4),
            ("C", 20, 1),
        ],

        "dominant_solution": [
            ("A", 5, 2),
            ("B", 8, 4),
            ("C", 12, 6),
        ],

        "conflicting_objectives": [
            ("A", 2, 15),
            ("B", 5, 9),
            ("C", 9, 5),
            ("D", 15, 2),
        ],

        "unsupported_pareto_point": [
            ("A", 1, 9),
            ("B", 6, 6),
            ("C", 9, 1),
        ],

        "equal_objective_values": [
            ("A", 5, 5),
            ("B", 5, 5),
            ("C", 8, 8),
        ],
    }

    return {
        name: tuple(
            ObjectiveCandidate(*values)
            for values in candidates
        )
        for name, candidates in definitions.items()
    }


def independent_pareto_ids(candidates):

    result = set()

    for current in candidates:

        dominated = any(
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

            if other.solution_id
            != current.solution_id
        )

        if not dominated:
            result.add(current.solution_id)

    return result


def main():

    print("=" * 75)
    print("M3.3.2 - CONTROLLED WEIGHT EXPERIMENTS")
    print("=" * 75)

    problems = create_problems()

    weights = generate_weight_combinations()

    evaluation_rows = []
    candidate_rows = []
    summary_rows = []

    maximum_error = 0.0

    for problem_id, candidates in problems.items():

        print(f"\nProblem: {problem_id}")

        front = find_pareto_front(candidates)

        pareto_ids = {
            item.solution_id for item in front
        }

        require(
            pareto_ids == independent_pareto_ids(candidates),
            "Pareto verification failed.",
        )

        selected_ids = set()
        weighted_optimal_ids = set()

        previous = None
        changes = 0

        for combination in weights:

            result = evaluate_weighted_candidates(
                candidates,
                combination,
            )

            reference = min(
                combination.distance_weight
                * item.distance_value

                + combination.risk_weight
                * item.risk_value

                for item in candidates
            )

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
                result.pareto_efficient,
                "Selected solution is dominated.",
            )

            require(
                result.selected_solution in pareto_ids,
                "Selected solution not in Pareto front.",
            )

            changed = (
                previous is not None
                and previous != result.selected_solution
            )

            changes += int(changed)

            previous = result.selected_solution

            selected_ids.add(
                result.selected_solution
            )

            weighted_optimal_ids.update(
                result.optimal_solution_ids
            )

            row = result.to_dict()

            row.update({
                "problem_id": problem_id,
                "reference_objective": reference,
                "objective_error": error,
                "selection_changed": changed,
                "validation_passed": True,
            })

            evaluation_rows.append(row)

            print(
                f"  D={combination.distance_weight:.1f} "
                f"| R={combination.risk_weight:.1f} "
                f"| Selected={result.selected_solution} "
                f"| Z={result.objective_value:.4f} "
                "| PASS"
            )

        for item in candidates:

            candidate_rows.append({
                "problem_id": problem_id,

                "solution_id": item.solution_id,

                "distance_value": item.distance_value,
                "risk_value": item.risk_value,

                "pareto_efficient":
                    item.solution_id in pareto_ids,

                "selected_by_weight_grid":
                    item.solution_id in selected_ids,

                "optimal_for_some_grid_weight":
                    item.solution_id in weighted_optimal_ids,
            })

        missed_points = (
            pareto_ids - weighted_optimal_ids
        )

        summary_rows.append({
            "problem_id": problem_id,

            "number_of_candidates": len(candidates),

            "weight_combinations": len(weights),

            "pareto_points": len(pareto_ids),

            "distinct_selected_solutions":
                len(selected_ids),

            "pareto_points_found_by_grid":
                len(pareto_ids & weighted_optimal_ids),

            "pareto_points_missed_by_grid":
                len(missed_points),

            "missed_solution_ids":
                ";".join(sorted(missed_points)),

            "weight_grid_coverage_percent": (
                100.0
                * len(pareto_ids & weighted_optimal_ids)
                / len(pareto_ids)
            ),

            "selection_changes": changes,

            "validation_passed": True,
        })

    evaluations = pd.DataFrame(
        evaluation_rows
    )

    candidates_table = pd.DataFrame(
        candidate_rows
    )

    problems_table = pd.DataFrame(
        summary_rows
    )

    require(len(evaluations) == 55, "Invalid count.")

    require(
        len(candidates_table) == 16,
        "Invalid candidate count.",
    )

    require(
        len(problems_table) == 5,
        "Invalid problem count.",
    )

    require(
        not evaluations.duplicated([
            "problem_id", "weight_id"
        ]).any(),
        "Duplicate evaluation records.",
    )

    require(
        evaluations["validation_passed"].all(),
        "Evaluation validation failed.",
    )

    unsupported = problems_table[
        problems_table["problem_id"]
        == "unsupported_pareto_point"
    ].iloc[0]

    require(
        unsupported["pareto_points"] == 3,
        "Expected three Pareto points.",
    )

    require(
        unsupported["missed_solution_ids"] == "B",
        "Unsupported-point check failed.",
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    outputs = {
        "controlled_weight_evaluations.csv":
            evaluations,

        "controlled_weight_candidates.csv":
            candidates_table,

        "controlled_weight_problems.csv":
            problems_table,
    }

    for name, table in outputs.items():

        table.to_csv(
            REPORT_DIR / name,
            index=False,
        )

        print(f"Saved: {name} | rows={len(table)}")

    summary = {
        "stage": "M3.3.2",

        "simulation_only": True,

        "experiment_type":
            "controlled_abstract_weight_evaluation",

        "number_of_problems": len(problems),

        "number_of_weight_combinations": len(weights),

        "number_of_candidates": len(candidates_table),

        "number_of_evaluations": len(evaluations),

        "maximum_objective_error": maximum_error,

        "all_selected_solutions_pareto_efficient": bool(
            evaluations["pareto_efficient"].all()
        ),

        "unsupported_pareto_point_demonstrated": True,

        "network_integration_tested": False,

        "validation_failures": 0,

        "experiment_passed": True,
    }

    output = (
        REPORT_DIR
        / "controlled_weight_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nPROBLEM SUMMARY")

    print(
        problems_table.to_string(index=False)
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(summary, indent=4)
    )

    print("\nControlled weight experiments: PASSED")


if __name__ == "__main__":
    main()