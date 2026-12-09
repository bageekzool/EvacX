import math
from dataclasses import replace
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from backend.geographic import network_data

from app.components.map_view import (
    load_reference_graph,
    get_edge_coordinates,
)

from app.components.geographic_solution import (
    nearest_node,
)

from src.spatial_risk_field import SpatialRiskField
from src.optimization_model import load_optimization_config
from src.risk_assignment import apply_risk_snapshot
from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.heuristic_cache import GeographicCache
from src.route_evaluator import evaluate_route
from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy
from src.feasibility_selection import choose_feasible_solution
from src.multi_scenario_loader import load_all_scenarios


router = APIRouter(
    prefix="/api/geographic",
    tags=["Academic Geographic Optimization"],
)


@router.get("/simulate")
def simulate(
    a_lat: float,
    a_lon: float,
    b_lat: float,
    b_lon: float,
    scenario_id: str = "fire_increasing_v1",
    radius: float = Query(600, ge=100, le=2000),
    risk_weight: float = Query(0.6, ge=0, le=1),
    algorithm: Literal["Dijkstra", "A*"] = "Dijkstra",
    policy: Literal[
        "Always Best",
        "Threshold Based",
    ] = "Threshold Based",
    threshold: float = Query(0.05, ge=0, le=0.2),
):

    scenarios = load_all_scenarios()

    if scenario_id not in scenarios:
        raise HTTPException(400, "Unknown scenario")

    graph = load_reference_graph().copy()

    network = network_data()
    bounds = network["bounds"]
    center = network["center"]

    for lat, lon in (
        (a_lat, a_lon),
        (b_lat, b_lon),
    ):
        if not (
            math.isfinite(lat)
            and math.isfinite(lon)
            and bounds[0][0] <= lat <= bounds[1][0]
            and bounds[0][1] <= lon <= bounds[1][1]
        ):
            raise HTTPException(
                400,
                "Reference point outside study area",
            )

    source = nearest_node(graph, (a_lat, a_lon))
    target = nearest_node(graph, (b_lat, b_lon))

    if source == target:
        raise HTTPException(
            400,
            "Select two distinct reference nodes",
        )

    scenario = scenarios[scenario_id]

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    selected_policy = (
        SelectionPolicy.ALWAYS_BEST
        if policy == "Always Best"
        else SelectionPolicy.THRESHOLD_BASED
    )

    effective_threshold = (
        0.0
        if policy == "Always Best"
        else threshold
    )

    policy_config = PolicyConfig(
        improvement_threshold=effective_threshold,
    )

    field = SpatialRiskField(
        latitude=center[0],
        longitude=center[1],
        radius_m=radius,
        flood_shape=2.0,
    )

    samples = {}

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):
        coords = get_edge_coordinates(
            graph, u, v, data
        )

        samples[(u, v, key)] = (
            (coords[0][0] + coords[-1][0]) / 2,
            (coords[0][1] + coords[-1][1]) / 2,
        )

    cache = (
        GeographicCache(graph)
        if algorithm == "A*"
        else None
    )

    selected_path = None
    switches = 0
    forced_switches = 0
    frames = []

    for frame in scenario.create_timeline().frames():

        risks = {
            edge: field.evaluate(
                latitude=point[0],
                longitude=point[1],
                hazard_type=scenario.hazard_type,
                intensity=frame.intensity,
            )
            for edge, point in samples.items()
        }

        snapshot = apply_risk_snapshot(
            graph,
            config,
            edge_risks=risks,
        )

        if algorithm == "A*":
            optimum = astar_search(
                snapshot,
                source,
                target,
                geographic_cache=cache,
            )
        else:
            optimum = dijkstra_search(
                snapshot,
                source,
                target,
            )

        candidate = (
            tuple(optimum.edge_path)
            if optimum.found
            else None
        )

        previous = selected_path
        previous_cost = None

        if previous is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                previous,
            )

            if evaluation.valid and evaluation.feasible:
                previous_cost = (
                    evaluation.total_combined_cost
                )

        decision = choose_feasible_solution(
            candidates={
                "candidate": (
                    optimum.total_combined_cost
                    if optimum.found else None
                ),
                "previous": previous_cost,
            },
            previous_solution=(
                "previous"
                if previous is not None
                else None
            ),
            policy=selected_policy,
            config=policy_config,
        )

        if decision.selected_solution == "candidate":
            selected_path = candidate

        elif decision.selected_solution == "previous":
            selected_path = previous

        else:
            selected_path = None

        switched = (
            previous is not None
            and selected_path is not None
            and previous != selected_path
        )

        if switched:
            switches += 1

            if previous_cost is None:
                forced_switches += 1

        distance = None
        objective = None
        maximum_risk = None
        gap = None
        geometry = []

        if selected_path is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                selected_path,
            )

            if not evaluation.valid or not evaluation.feasible:
                raise RuntimeError(
                    "Invalid academic solution"
                )

            distance = evaluation.total_distance_m
            objective = evaluation.total_combined_cost

            maximum_risk = max(
                (risks[edge] for edge in selected_path),
                default=0.0,
            )

            if not optimum.found:
                raise RuntimeError(
                    "Reference solution mismatch"
                )

            gap = objective - optimum.total_combined_cost

            if gap < -1e-8:
                raise RuntimeError(
                    "Negative objective gap"
                )

            gap = max(0.0, gap)

            geometry = [
                get_edge_coordinates(
                    snapshot,
                    u,
                    v,
                    snapshot.edges[u, v, key],
                )
                for u, v, key in selected_path
            ]

        elif optimum.found:
            raise RuntimeError(
                "Available solution was lost"
            )

        frames.append({
            "step": frame.step,
            "intensity": frame.intensity,
            "available": selected_path is not None,
            "distance_m": distance,
            "objective": objective,
            "optimal_objective": (
                optimum.total_combined_cost
                if optimum.found else None
            ),
            "objective_gap": gap,
            "maximum_risk": maximum_risk,
            "runtime_ms": optimum.runtime_ms,
            "switches": switches,
            "forced_switches": forced_switches,
            "geometry": geometry,
        })

    return {
        "scenario_id": scenario_id,
        "algorithm": algorithm,
        "policy": policy,
        "risk_weight": risk_weight,
        "distance_weight": 1.0 - risk_weight,
        "threshold": effective_threshold,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "frames": frames,
        "simulation_only": True,
        "live_disaster_data": False,
    }
