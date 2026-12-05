import json
import math
from pathlib import Path

import pandas as pd

from src.multi_scenario_loader import load_all_scenarios

from src.multi_model_evaluation import (
    MultiModelEvaluationEngine,
    ModelEvaluationConfig,
)

from src.weight_analysis import (
    generate_weight_combinations,
    calculate_weighted_objective,
)

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy

from src.advanced_temporal_policy import (
    evaluate_advanced_temporal_policy,
    summarize_advanced_records,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-8
RADIUS = 300.0
SHAPE = 2.0

# Abstract mathematical candidates.
# These values do not represent real roads.
CANDIDATES = (
    ("S1", 5.0, 0.0),
    ("S2", 6.0, 50.0),
    ("S3", 7.0, 100.0),
    ("S4", 9.0, 175.0),
    ("S5", 12.0, 250.0),
)

POLICIES = (
    ("always_best", SelectionPolicy.ALWAYS_BEST, 0.0),
    ("threshold_0pct", SelectionPolicy.THRESHOLD_BASED, 0.0),
    ("threshold_5pct", SelectionPolicy.THRESHOLD_BASED, 0.05),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def independent_model(distance, intensity, hazard):

    base = max(0.0, 1.0 - distance / RADIUS)

    if hazard == "synthetic_fire":
        return intensity * base

    if hazard == "synthetic_flood":
        return intensity * base ** SHAPE

    raise ValueError(f"Unknown hazard: {hazard}")


def candidate_available(solution_id, step):

    # Artificial availability schedule for
    # testing loss and recovery events.

    if step == 3:
        return False

    if step == 2 and solution_id == "S1":
        return False

    if step == 5 and solution_id == "S5":
        return False

    return True


def build_frames(scenario, weights, engine):

    frames = []
    input_rows = []
    maximum_error = 0.0

    for frame in engine.iter_frames(scenario):

        costs = {}

        for candidate, model_value in zip(
            CANDIDATES,
            frame.risk_values,
            strict=True,
        ):

            solution_id, distance_value, sample = candidate

            reference_model = independent_model(
                sample,
                frame.intensity,
                scenario.hazard_type,
            )

            model_error = abs(
                model_value - reference_model
            )

            require(
                model_error <= TOL,
                "Model calculation mismatch.",
            )

            # Abstract normalized objective components.
            risk_value = distance_value * model_value

            objective = calculate_weighted_objective(
                distance_value,
                risk_value,
                weights,
            )

            reference_objective = (
                weights.distance_weight * distance_value
                + weights.risk_weight
                * distance_value * reference_model
            )

            error = abs(objective - reference_objective)

            require(
                error <= TOL,
                "Weighted objective mismatch.",
            )

            maximum_error = max(
                maximum_error, error, model_error
            )

            available = candidate_available(
                solution_id,
                frame.step,
            )

            costs[solution_id] = (
                objective if available else None
            )

            input_rows.append({
                "scenario_id": scenario.scenario_id,
                "hazard_type": scenario.hazard_type,
                "step": frame.step,
                "intensity": frame.intensity,
                "weight_id": weights.identifier,
                "distance_weight": weights.distance_weight,
                "risk_weight": weights.risk_weight,
                "solution_id": solution_id,
                "distance_value": distance_value,
                "model_value": model_value,
                "risk_value": risk_value,
                "objective_value": objective,
                "available": available,
                "objective_error": error,
                "validation_passed": True,
            })

        frames.append(costs)

    return frames, input_rows, maximum_error


def validate_policy(frames, records, threshold):

    require(
        len(frames) == len(records),
        "Unexpected decision count.",
    )

    previous = None

    for step, (frame, record) in enumerate(
        zip(frames, records, strict=True)
    ):

        feasible = {
            name: cost
            for name, cost in frame.items()
            if cost is not None
        }

        require(record.step == step, "Invalid step.")

        require(
            record.previous_solution == previous,
            "Previous solution mismatch.",
        )

        if not feasible:

            require(
                record.selected_solution is None
                and record.selected_cost is None
                and record.optimal_cost is None,
                "Invalid unavailable state.",
            )

        else:

            require(
                record.selected_solution in feasible,
                "Selected unavailable candidate.",
            )

            optimum = min(feasible.values())

            selected = feasible[record.selected_solution]

            require(
                math.isclose(
                    record.selected_cost,
                    selected,
                    abs_tol=TOL,
                ),
                "Selected cost mismatch.",
            )

            require(
                math.isclose(
                    record.optimal_cost,
                    optimum,
                    abs_tol=TOL,
                ),
                "Reference optimum mismatch.",
            )

            gap = selected - optimum

            require(
                math.isclose(
                    record.objective_gap,
                    gap,
                    abs_tol=TOL,
                ),
                "Objective gap mismatch.",
            )

            if threshold == 0 or previous not in feasible:

                require(
                    gap <= TOL,
                    "Expected optimal solution.",
                )

            elif record.selected_solution == previous:

                previous_cost = feasible[previous]

                if previous_cost > 0:

                    improvement = (
                        previous_cost - optimum
                    ) / previous_cost

                    require(
                        improvement <= threshold + TOL,
                        "Retention threshold violated.",
                    )

            else:

                require(
                    gap <= TOL,
                    "Replacement is not optimal.",
                )

                previous_cost = feasible[previous]

                require(
                    previous_cost > 0,
                    "Invalid improvement from zero cost.",
                )

                improvement = (
                    previous_cost - optimum
                ) / previous_cost

                require(
                    improvement + TOL >= threshold,
                    "Insufficient improvement.",
                )

            if optimum > 0:

                bound = threshold / (1 - threshold)

                require(
                    gap / optimum <= bound + TOL,
                    "Relative gap bound exceeded.",
                )

        previous = record.selected_solution


def main():

    print("=" * 75)
    print("M3.4.2 - INTEGRATED SIMULATION VALIDATION")
    print("=" * 75)

    audit = json.loads(
        (REPORT_DIR / "system_integration_audit.json")
        .read_text(encoding="utf-8-sig")
    )

    require(
        audit["audit_passed"] is True,
        "System audit did not pass.",
    )

    scenarios = load_all_scenarios()
    weights = generate_weight_combinations()

    require(len(scenarios) == 6, "Invalid scenario count.")
    require(len(weights) == 11, "Invalid weight count.")

    engine = MultiModelEvaluationEngine(
        distances_m=tuple(
            sample for _, _, sample in CANDIDATES
        ),
        config=ModelEvaluationConfig(
            radius_m=RADIUS,
            flood_shape=SHAPE,
        ),
    )

    all_inputs = []
    all_decisions = []
    all_summaries = []

    maximum_error = 0.0
    equivalence_checks = 0

    for scenario in scenarios.values():

        print(f"\nScenario: {scenario.scenario_id}")

        for combination in weights:

            frames, inputs, error = build_frames(
                scenario,
                combination,
                engine,
            )

            require(
                len(frames) == 7,
                "Unexpected timeline length.",
            )

            all_inputs.extend(inputs)

            maximum_error = max(maximum_error, error)

            baseline_sequence = None

            for policy_id, policy, threshold in POLICIES:

                records = evaluate_advanced_temporal_policy(
                    frames,
                    policy=policy,
                    config=PolicyConfig(
                        improvement_threshold=threshold
                    ),
                )

                validate_policy(
                    frames,
                    records,
                    threshold,
                )

                summary = summarize_advanced_records(records)

                require(
                    summary["available_steps"] == 6,
                    "Availability mismatch.",
                )

                require(
                    summary["unavailable_steps"] == 1,
                    "Unavailable step count mismatch.",
                )

                require(
                    summary["solution_losses"] == 1,
                    "Solution loss verification failed.",
                )

                require(
                    summary["solution_recoveries"] == 1,
                    "Solution recovery verification failed.",
                )

                sequence = [
                    record.selected_solution
                    for record in records
                ]

                if policy_id == "always_best":

                    baseline_sequence = sequence

                elif policy_id == "threshold_0pct":

                    require(
                        sequence == baseline_sequence,
                        "Zero-threshold equivalence failed.",
                    )

                    equivalence_checks += 1

                metadata = {
                    "scenario_id": scenario.scenario_id,
                    "hazard_type": scenario.hazard_type,
                    "weight_id": combination.identifier,
                    "distance_weight":
                        combination.distance_weight,
                    "risk_weight":
                        combination.risk_weight,
                    "policy_id": policy_id,
                    "threshold": threshold,
                    "validation_passed": True,
                }

                for record in records:

                    row = record.to_dict()
                    row.update(metadata)
                    all_decisions.append(row)

                summary.pop("event_counts", None)
                summary.update(metadata)

                all_summaries.append(summary)

        print("  All weight and policy evaluations: PASS")

    inputs = pd.DataFrame(all_inputs)
    decisions = pd.DataFrame(all_decisions)
    summaries = pd.DataFrame(all_summaries)

    require(len(inputs) == 2310, "Invalid input count.")
    require(len(decisions) == 1386, "Invalid decision count.")
    require(len(summaries) == 198, "Invalid summary count.")

    require(
        equivalence_checks == 66,
        "Invalid equivalence check count.",
    )

    require(
        not decisions.duplicated([
            "scenario_id",
            "weight_id",
            "policy_id",
            "step",
        ]).any(),
        "Duplicate decisions.",
    )

    overall = (
        summaries.groupby("policy_id", sort=False)
        .agg(
            evaluations=("scenario_id", "size"),
            total_steps=("total_steps", "sum"),
            available_steps=("available_steps", "sum"),
            total_switches=("total_switches", "sum"),
            voluntary_switches=("voluntary_switches", "sum"),
            forced_switches=("forced_switches", "sum"),
            solution_losses=("solution_losses", "sum"),
            solution_recoveries=("solution_recoveries", "sum"),
            total_selected_cost=("total_selected_cost", "sum"),
            total_optimal_cost=("total_optimal_cost", "sum"),
            total_objective_gap=("total_objective_gap", "sum"),
        )
        .reset_index()
    )

    overall["pooled_relative_gap_percent"] = (
        100.0 * overall["total_objective_gap"]
        / overall["total_optimal_cost"]
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    outputs = {
        "integrated_simulation_inputs.csv": inputs,
        "integrated_simulation_decisions.csv": decisions,
        "integrated_simulation_summaries.csv": summaries,
        "integrated_simulation_overall.csv": overall,
    }

    for name, table in outputs.items():

        table.to_csv(
            REPORT_DIR / name,
            index=False,
        )

        print(f"Saved: {name} | rows={len(table)}")

    result = {
        "stage": "M3.4.2",
        "simulation_only": True,
        "experiment_type":
            "abstract_integrated_simulation_validation",

        "number_of_scenarios": len(scenarios),
        "number_of_weight_combinations": len(weights),
        "number_of_policies": len(POLICIES),
        "candidates_per_frame": len(CANDIDATES),

        "input_records": len(inputs),
        "policy_evaluations": len(summaries),
        "decision_records": len(decisions),

        "zero_threshold_equivalence_checks":
            equivalence_checks,

        "maximum_calculation_error": maximum_error,
        "validation_failures": 0,

        "functional_integration_tested": True,

        "network_integration_tested": False,
        "vehicle_movement_simulated": False,
        "physical_hazard_model": False,

        "validation_passed": True,
    }

    output = (
        REPORT_DIR
        / "integrated_simulation_summary.json"
    )

    output.write_text(
        json.dumps(result, indent=4, allow_nan=False),
        encoding="utf-8",
    )

    print("\nPOLICY COMPARISON")
    print(overall.to_string(index=False))

    print("\nFINAL SUMMARY")
    print(json.dumps(result, indent=4))

    print("\nIntegrated simulation validation: PASSED")


if __name__ == "__main__":
    main()