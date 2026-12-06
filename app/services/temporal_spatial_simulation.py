import math

from app.services.spatial_simulation import (
    solve_spatial_snapshot,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from src.route_evaluator import evaluate_route

from src.feasibility_selection import (
    choose_feasible_solution,
)

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy


def run_temporal_spatial_simulation(
    graph,
    source,
    target,
    scenario_id,
    center_x=950.0,
    center_y=950.0,
    radius=600.0,
    risk_weight=0.6,
    algorithm="Dijkstra",
    policy_name="Threshold Based",
    threshold=0.05,
):

    if graph.graph.get("simulation_only") is not True:
        raise ValueError("Synthetic network required.")

    if (
        graph.graph.get("coordinate_system")
        != "synthetic_cartesian"
    ):
        raise ValueError("Invalid coordinate system.")

    if not 0 <= threshold < 1:
        raise ValueError("Invalid threshold.")

    policies = {
        "Always Best": SelectionPolicy.ALWAYS_BEST,
        "Threshold Based": SelectionPolicy.THRESHOLD_BASED,
    }

    if policy_name not in policies:
        raise ValueError("Invalid policy.")

    policy = policies[policy_name]

    effective_threshold = (
        0.0
        if policy == SelectionPolicy.ALWAYS_BEST
        else threshold
    )

    scenarios = load_all_scenarios()
    scenario = scenarios[scenario_id]

    timeline = scenario.create_timeline()

    policy_config = PolicyConfig(
        improvement_threshold=effective_threshold,
    )

    previous_path = None

    records = []
    snapshots = []

    for frame in timeline.frames():

        output = solve_spatial_snapshot(
            graph=graph,
            source=source,
            target=target,
            hazard_type=scenario.hazard_type,
            center_x=center_x,
            center_y=center_y,
            radius=radius,
            intensity=frame.intensity,
            risk_weight=risk_weight,
            algorithm=algorithm,
        )

        snapshot = output["graph"]
        optimal = output["result"]

        candidate_path = (
            tuple(optimal.edge_path)
            if optimal.found
            else None
        )

        candidates = {
            "candidate": (
                optimal.total_combined_cost
                if optimal.found
                else None
            )
        }

        previous_id = None
        previous_feasible = False

        if previous_path is not None:

            previous_id = "previous"

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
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

        decision = choose_feasible_solution(
            candidates=candidates,
            previous_solution=previous_id,
            policy=policy,
            config=policy_config,
        )

        if decision.selected_solution == "previous":

            selected_path = previous_path

        elif decision.selected_solution == "candidate":

            selected_path = candidate_path

        else:

            selected_path = None

        switched = (
            previous_path is not None
            and selected_path is not None
            and previous_path != selected_path
        )

        distance = None
        objective = None
        maximum_risk = None

        if selected_path is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                selected_path,
            )

            if not (
                evaluation.valid
                and evaluation.feasible
            ):
                raise RuntimeError(
                    "Invalid selected solution."
                )

            distance = evaluation.total_distance_m
            objective = evaluation.total_combined_cost

            maximum_risk = max(
                (
                    snapshot[u][v][key]["risk"]
                    for u, v, key in selected_path
                ),
                default=0.0,
            )

            if not math.isclose(
                objective,
                decision.selected_cost,
                rel_tol=1e-9,
                abs_tol=1e-8,
            ):
                raise RuntimeError(
                    "Selected cost mismatch."
                )

            optimum = optimal.total_combined_cost
            gap = objective - optimum

            if gap < -1e-8:
                raise RuntimeError(
                    "Negative objective gap."
                )

            if optimum > 0:

                bound = (
                    effective_threshold
                    / (1.0 - effective_threshold)
                )

                if gap / optimum > bound + 1e-8:
                    raise RuntimeError(
                        "Threshold bound violated."
                    )

            elif abs(gap) > 1e-8:

                raise RuntimeError(
                    "Zero objective mismatch."
                )

        elif optimal.found:

            raise RuntimeError(
                "Available solution was lost."
            )

        if selected_path is None:

            event = (
                "solution_loss"
                if previous_path is not None
                else "unavailable"
            )

        elif previous_path is None:

            event = "solution_available"

        elif switched and not previous_feasible:

            event = "forced_switch"

        elif switched:

            event = "voluntary_switch"

        else:

            event = "retained"

        records.append({
            "step": frame.step,
            "intensity": frame.intensity,

            "distance_m": distance,
            "objective": objective,

            "optimal_objective": (
                optimal.total_combined_cost
                if optimal.found
                else None
            ),

            "objective_gap": decision.objective_gap,

            "maximum_risk": maximum_risk,

            "available": selected_path is not None,
            "switch": switched,
            "event": event,

            "runtime_ms": optimal.runtime_ms,

            "affected_edges": sum(
                r > 0
                for r in output["risks"].values()
            ),
        })

        snapshots.append({
            "graph": snapshot,
            "risks": output["risks"],
            "selected_path": selected_path,
            "intensity": frame.intensity,
        })

        previous_path = selected_path

    return {
        "scenario_id": scenario_id,
        "hazard_type": scenario.hazard_type,
        "source": source,
        "target": target,
        "algorithm": algorithm,
        "policy": policy_name,
        "threshold": effective_threshold,
        "risk_weight": risk_weight,

        "records": records,
        "snapshots": snapshots,

        "simulation_only": True,
        "geographic_routing": False,
        "validation_passed": True,
    }
