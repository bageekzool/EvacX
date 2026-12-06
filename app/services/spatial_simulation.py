import math

from dataclasses import replace

import networkx as nx

from src.optimization_model import load_optimization_config
from src.graph_costs import enrich_graph, create_feasible_graph
from src.risk_assignment import apply_risk_snapshot
from src.cartesian_risk import calculate_cartesian_risks
from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.route_evaluator import evaluate_route


def solve_spatial_snapshot(
    graph,
    source,
    target,
    hazard_type,
    center_x=950.0,
    center_y=950.0,
    radius=600.0,
    intensity=0.8,
    risk_weight=0.6,
    algorithm="Dijkstra",
):

    if (
        graph.graph.get("coordinate_system")
        != "synthetic_cartesian"
    ):
        raise ValueError("Expected synthetic network.")

    if graph.graph.get("simulation_only") is not True:
        raise ValueError("Synthetic network required.")

    if source not in graph or target not in graph:
        raise ValueError("Invalid node.")

    if source == target:
        raise ValueError("Nodes must be different.")

    if not math.isfinite(risk_weight):
        raise ValueError("Invalid weight.")

    if not 0 <= risk_weight <= 1:
        raise ValueError("Invalid weight.")

    if algorithm not in ("Dijkstra", "A*"):
        raise ValueError("Unsupported algorithm.")

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    risks = calculate_cartesian_risks(
        graph=graph,
        hazard_type=hazard_type,
        center_x=center_x,
        center_y=center_y,
        radius=radius,
        intensity=intensity,
    )

    baseline = enrich_graph(
        graph,
        config,
    )

    snapshot = apply_risk_snapshot(
        baseline,
        config,
        edge_risks=risks,
    )

    search = (
        dijkstra_search
        if algorithm == "Dijkstra"
        else astar_search
    )

    result = search(
        snapshot,
        source,
        target,
    )

    feasible = create_feasible_graph(snapshot)

    try:

        reference = nx.shortest_path_length(
            feasible,
            source,
            target,
            weight="combined_cost",
        )

    except nx.NetworkXNoPath:

        reference = None

    if result.found != (reference is not None):

        raise RuntimeError(
            "Reference reachability mismatch."
        )

    if result.found:

        evaluation = evaluate_route(
            snapshot,
            source,
            target,
            result.edge_path,
        )

        if not evaluation.valid:

            raise RuntimeError(
                "Invalid solution."
            )

        if not evaluation.feasible:

            raise RuntimeError(
                "Infeasible solution."
            )

        if not math.isclose(
            result.total_combined_cost,
            reference,
            rel_tol=1e-9,
            abs_tol=1e-8,
        ):

            raise RuntimeError(
                "Objective mismatch."
            )

    return {
        "result": result,
        "graph": snapshot,
        "risks": risks,
        "reference_objective": reference,
        "algorithm": algorithm,
        "risk_weight": risk_weight,
        "simulation_only": True,
        "geographic_routing": False,
        "validation_passed": True,
    }
