import math
import random
from dataclasses import replace

import networkx as nx

from src.graph_costs import enrich_graph
from src.risk_assignment import apply_risk_snapshot
from src.optimization_model import load_optimization_config

from src.multi_hazard_engine import (
    MultiHazardEngine,
    MultiHazardConfig,
)

from src.multi_scenario_loader import load_all_scenarios

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.route_evaluator import evaluate_route

from src.feasibility_selection import choose_feasible_solution
from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy


def create_abstract_network(reference_graph, seed=42):

    rng = random.Random(seed)

    graph = nx.MultiDiGraph()

    mapping = {
        node: index
        for index, node in enumerate(reference_graph.nodes)
    }

    graph.add_nodes_from(mapping.values())

    for u, v, key in reference_graph.edges(keys=True):

        graph.add_edge(
            mapping[u],
            mapping[v],
            key=key,
            length=rng.uniform(20.0, 200.0),
        )

    return graph


def run_network_simulation(
    reference_graph,
    scenario_id,
    risk_weight=0.6,
    threshold=0.05,
    seed=42,
):

    graph = create_abstract_network(
        reference_graph,
        seed,
    )

    rng = random.Random(seed)

    component = sorted(
        max(
            nx.strongly_connected_components(graph),
            key=len,
        )
    )

    if len(component) < 2:
        raise ValueError("Insufficient connected nodes.")

    source, target = rng.sample(component, 2)

    sample_distances = {
        edge: rng.uniform(0.0, 600.0)
        for edge in graph.edges(keys=True)
    }

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    baseline = enrich_graph(graph, config)

    scenario = load_all_scenarios()[scenario_id]

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=300.0,
            flood_shape=2.0,
        )
    )

    previous_path = None
    records = []

    for frame in engine.iter_frames(
        scenario,
        sample_distances,
    ):

        snapshot = apply_risk_snapshot(
            baseline,
            config,
            edge_risks=frame["risk_values"],
        )

        dijkstra = dijkstra_search(
            snapshot,
            source,
            target,
        )

        astar = astar_search(
            snapshot,
            source,
            target,
        )

        assert dijkstra.found == astar.found

        feasible = nx.MultiDiGraph()
        feasible.add_nodes_from(snapshot.nodes)

        for u, v, key, data in snapshot.edges(
            keys=True,
            data=True,
        ):

            if data["feasible"] is True:

                feasible.add_edge(
                    u,
                    v,
                    key=key,
                    combined_cost=data["combined_cost"],
                )

        try:

            optimum = nx.shortest_path_length(
                feasible,
                source,
                target,
                weight="combined_cost",
            )

        except nx.NetworkXNoPath:

            optimum = None

        assert dijkstra.found == (optimum is not None)

        if optimum is not None:

            for result in (dijkstra, astar):

                assert math.isclose(
                    result.total_combined_cost,
                    optimum,
                    rel_tol=1e-9,
                    abs_tol=1e-8,
                )

        candidate_path = (
            tuple(dijkstra.edge_path)
            if dijkstra.found
            else None
        )

        candidates = {
            "candidate": optimum,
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
            candidates,
            previous_solution=previous_id,
            policy=SelectionPolicy.THRESHOLD_BASED,
            config=PolicyConfig(
                improvement_threshold=threshold,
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

        if selected is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                selected,
            )

            assert evaluation.valid
            assert evaluation.feasible

            assert math.isclose(
                evaluation.total_combined_cost,
                decision.selected_cost,
                abs_tol=1e-8,
            )

            gap = decision.selected_cost - optimum

            assert gap >= -1e-8

            if optimum > 0:

                assert (
                    gap / optimum
                    <= threshold / (1.0 - threshold)
                    + 1e-8
                )

            else:

                assert abs(gap) <= 1e-8

        else:

            assert optimum is None

        feasible_count = feasible.number_of_edges()

        records.append({
            "step": frame["step"],
            "intensity": frame["intensity"],
            "available": selected is not None,
            "optimal_objective": optimum,
            "selected_objective": decision.selected_cost,
            "objective_gap": decision.objective_gap,
            "switch": changed,

            "forced_switch": (
                changed and not previous_feasible
            ),

            "feasible_edges": feasible_count,

            "infeasible_edges": (
                snapshot.number_of_edges()
                - feasible_count
            ),

            "dijkstra_runtime_ms": dijkstra.runtime_ms,
            "astar_runtime_ms": astar.runtime_ms,

            "dijkstra_expanded_nodes":
                dijkstra.expanded_nodes,

            "astar_expanded_nodes":
                astar.expanded_nodes,
        })

        previous_path = selected

    return {
        "scenario_id": scenario_id,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "risk_weight": risk_weight,
        "threshold": threshold,
        "records": records,
        "simulation_only": True,
        "abstract_network": True,
        "reference_topology_used": True,
        "geographic_routing": False,
        "physical_hazard_model": False,
    }