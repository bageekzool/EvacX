import json
import math

from dataclasses import replace
from pathlib import Path

import networkx as nx
import pandas as pd

from experiments.multi_hazard_integration import (
    create_test_graph,
)

from src.multi_hazard_engine import (
    MultiHazardEngine,
    MultiHazardConfig,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from src.optimization_model import (
    load_optimization_config,
)

from src.graph_costs import (
    enrich_graph,
    create_feasible_graph,
)

from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search

from src.route_evaluator import evaluate_route

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy

from src.feasibility_selection import (
    choose_feasible_solution,
)


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-8

SOURCE = "A"
TARGET = "E"

WEIGHTS = (
    ("distance_priority", 0.8, 0.2),
    ("default", 0.4, 0.6),
    ("risk_priority", 0.2, 0.8),
)

POLICIES = (
    ("always_best", SelectionPolicy.ALWAYS_BEST, 0.0),
    ("threshold_0pct", SelectionPolicy.THRESHOLD_BASED, 0.0),
    ("threshold_5pct", SelectionPolicy.THRESHOLD_BASED, 0.05),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(first, second):

    return math.isclose(
        first,
        second,
        rel_tol=1e-9,
        abs_tol=TOL,
    )


def reference_optimum(graph):

    feasible = create_feasible_graph(graph)

    try:

        return nx.shortest_path_length(
            feasible,
            SOURCE,
            TARGET,
            weight="combined_cost",
        )

    except nx.NetworkXNoPath:

        return None


def validate_search(graph, result, optimum):

    if optimum is None:

        require(
            not result.found,
            "Unexpected solution found.",
        )

        return 0.0

    require(
        result.found,
        "Expected feasible solution.",
    )

    evaluation = evaluate_route(
        graph,
        SOURCE,
        TARGET,
        result.edge_path,
    )

    require(
        evaluation.valid and evaluation.feasible,
        "Invalid search result.",
    )

    require(
        close(
            evaluation.total_combined_cost,
            result.total_combined_cost,
        ),
        "Search objective mismatch.",
    )

    require(
        close(
            evaluation.total_distance_m,
            result.total_distance_m,
        ),
        "Distance mismatch.",
    )

    error = abs(
        result.total_combined_cost - optimum
    )

    require(
        error <= TOL,
        "Reference optimality mismatch.",
    )

    return error


def select_path(
    graph,
    optimum_result,
    previous_path,
    policy,
    threshold,
):

    candidates = {
        "candidate": (
            optimum_result.total_combined_cost
            if optimum_result.found
            else None
        )
    }

    candidate_path = (
        tuple(
            tuple(edge)
            for edge in optimum_result.edge_path
        )
        if optimum_result.found
        else None
    )

    previous_id = None
    previous_feasible = False

    if previous_path is not None:

        previous_id = "previous"

        evaluation = evaluate_route(
            graph,
            SOURCE,
            TARGET,
            previous_path,
        )

        previous_feasible = (
            evaluation.valid
            and evaluation.feasible
        )

        candidates["previous"] = (
            evaluation.total_combined_cost
            if previous_feasible
            else None
        )

        require(
            not previous_feasible
            or optimum_result.found,
            "Feasible previous solution but no optimum.",
        )

    decision = choose_feasible_solution(
        candidates,
        previous_solution=previous_id,
        policy=policy,
        config=PolicyConfig(
            improvement_threshold=threshold
        ),
    )

    if decision.selected_solution == "previous":

        selected = previous_path

    elif decision.selected_solution == "candidate":

        selected = candidate_path

    else:

        selected = None

    changed = (
        previous_path is not None
        and selected is not None
        and selected != previous_path
    )

    if selected is None:

        event = (
            "solution_loss"
            if previous_path is not None
            else "unavailable"
        )

    elif previous_path is None:

        event = "solution_available"

    elif changed:

        event = (
            "voluntary_switch"
            if previous_feasible
            else "forced_switch"
        )

    else:

        event = "retained"

    return selected, decision, event, changed


def validate_selection(
    graph,
    path,
    decision,
    optimum,
    threshold,
):

    if path is None:

        require(
            optimum is None,
            "Available solution was not selected.",
        )

        return

    evaluation = evaluate_route(
        graph,
        SOURCE,
        TARGET,
        path,
    )

    require(
        evaluation.valid
        and evaluation.feasible,
        "Selected solution violates constraints.",
    )

    require(
        close(
            evaluation.total_combined_cost,
            decision.selected_cost,
        ),
        "Selected objective mismatch.",
    )

    gap = (
        evaluation.total_combined_cost
        - optimum
    )

    require(
        gap >= -TOL,
        "Negative objective gap.",
    )

    if optimum > 0:

        bound = threshold / (1 - threshold)

        require(
            gap / optimum <= bound + TOL,
            "Relative gap bound exceeded.",
        )

    else:

        require(
            abs(gap) <= TOL,
            "Invalid zero-cost selection.",
        )


def main():

    print("=" * 70)
    print("M4.1.4 - INTEGRATED EDUCATIONAL SIMULATION")
    print("=" * 70)

    graph, sample_distances = create_test_graph()

    original_config = load_optimization_config()

    scenarios = load_all_scenarios()

    require(
        len(scenarios) == 6,
        "Unexpected scenario count.",
    )

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=300.0,
            flood_shape=2.0,
        )
    )

    search_rows = []
    decision_rows = []

    maximum_error = 0.0
    equivalence_checks = 0
    snapshot_count = 0

    for weight_id, distance_weight, risk_weight in WEIGHTS:

        config = replace(
            original_config,
            distance_weight=distance_weight,
            risk_weight=risk_weight,
        )

        baseline = enrich_graph(graph, config)

        original_attributes = {
            (u, v, key): dict(data)
            for u, v, key, data
            in baseline.edges(
                keys=True, data=True
            )
        }

        for scenario in scenarios.values():

            previous = {
                policy_id: None
                for policy_id, _, _ in POLICIES
            }

            for frame in engine.iter_frames(
                scenario,
                sample_distances,
            ):

                snapshot = apply_risk_snapshot(
                    baseline,
                    config,
                    edge_risks=frame["risk_values"],
                )

                snapshot_count += 1

                optimum = reference_optimum(snapshot)

                dijkstra = dijkstra_search(
                    snapshot,
                    SOURCE,
                    TARGET,
                )

                astar = astar_search(
                    snapshot,
                    SOURCE,
                    TARGET,
                )

                metadata = {
                    "scenario_id": scenario.scenario_id,
                    "hazard_type": scenario.hazard_type,
                    "weight_id": weight_id,
                    "distance_weight": distance_weight,
                    "risk_weight": risk_weight,
                    "step": frame["step"],
                    "intensity": frame["intensity"],
                }

                for result in (dijkstra, astar):

                    error = validate_search(
                        snapshot,
                        result,
                        optimum,
                    )

                    maximum_error = max(
                        maximum_error,
                        error,
                    )

                    search_rows.append({
                        **metadata,
                        "algorithm": result.algorithm,
                        "found": result.found,
                        "objective": result.total_combined_cost,
                        "distance_m": result.total_distance_m,
                        "reference_objective": optimum,
                        "objective_error": error,
                        "runtime_ms": result.runtime_ms,
                        "expanded_nodes": result.expanded_nodes,
                        "relaxed_edges": result.relaxed_edges,
                        "validation_passed": True,
                    })

                for policy_id, policy, threshold in POLICIES:

                    selected, decision, event, changed = (
                        select_path(
                            snapshot,
                            dijkstra,
                            previous[policy_id],
                            policy,
                            threshold,
                        )
                    )

                    validate_selection(
                        snapshot,
                        selected,
                        decision,
                        optimum,
                        threshold,
                    )

                    previous[policy_id] = selected

                    decision_rows.append({
                        **metadata,
                        "policy_id": policy_id,
                        "threshold": threshold,
                        "available": selected is not None,
                        "selected_cost": decision.selected_cost,
                        "optimal_cost": optimum,
                        "objective_gap": decision.objective_gap,
                        "event": event,
                        "changed": changed,
                        "reason": decision.reason,
                        "validation_passed": True,
                    })

                require(
                    previous["always_best"]
                    == previous["threshold_0pct"],
                    "Zero-threshold equivalence failed.",
                )

                equivalence_checks += 1

            print(
                f"{weight_id} | "
                f"{scenario.scenario_id} | PASS"
            )

        for edge, attributes in original_attributes.items():

            u, v, key = edge

            require(
                dict(baseline[u][v][key]) == attributes,
                "Baseline graph modified.",
            )

    searches = pd.DataFrame(search_rows)
    decisions = pd.DataFrame(decision_rows)

    require(snapshot_count == 126, "Invalid snapshot count.")
    require(len(searches) == 252, "Invalid search count.")
    require(len(decisions) == 378, "Invalid decision count.")
    require(equivalence_checks == 126, "Invalid equivalence count.")

    require(
        not decisions.duplicated([
            "scenario_id",
            "weight_id",
            "step",
            "policy_id",
        ]).any(),
        "Duplicate decisions.",
    )

    overall = (
        decisions.groupby("policy_id", sort=False)
        .agg(
            total_steps=("step", "size"),
            available_steps=("available", "sum"),
            switches=("changed", "sum"),
            total_selected_cost=("selected_cost", "sum"),
            total_optimal_cost=("optimal_cost", "sum"),
            total_objective_gap=("objective_gap", "sum"),
        )
        .reset_index()
    )

    overall["pooled_relative_gap_percent"] = [
        100.0 * gap / optimum
        if optimum > 0 else 0.0
        for gap, optimum in zip(
            overall["total_objective_gap"],
            overall["total_optimal_cost"],
            strict=True,
        )
    ]

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    searches.to_csv(
        REPORT_DIR / "final_simulation_searches.csv",
        index=False,
    )

    decisions.to_csv(
        REPORT_DIR / "final_simulation_decisions.csv",
        index=False,
    )

    overall.to_csv(
        REPORT_DIR / "final_simulation_overall.csv",
        index=False,
    )

    summary = {
        "stage": "M4.1.4",
        "simulation_only": True,
        "graph_type": "abstract_synthetic_graph",
        "scenarios": len(scenarios),
        "weight_configurations": len(WEIGHTS),
        "algorithms": 2,
        "policies": len(POLICIES),
        "snapshots": snapshot_count,
        "search_evaluations": len(searches),
        "policy_decisions": len(decisions),
        "zero_threshold_equivalence_checks":
            equivalence_checks,
        "maximum_objective_error": maximum_error,
        "baseline_preserved": True,
        "synthetic_end_to_end_tested": True,
        "real_road_integration_tested": False,
        "vehicle_movement_simulated": False,
        "physical_hazard_model": False,
        "real_world_safety_validated": False,
        "validation_failures": 0,
        "simulation_passed": True,
    }

    output = (
        REPORT_DIR
        / "final_simulation_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nPOLICY COMPARISON")
    print(overall.to_string(index=False))

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nIntegrated educational simulation: PASSED")


if __name__ == "__main__":
    main()