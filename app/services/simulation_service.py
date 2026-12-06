from dataclasses import replace

from experiments.multi_hazard_integration import (
    create_test_graph,
)

from experiments.final_integrated_simulation import (
    select_path,
    reference_optimum,
    validate_search,
    validate_selection,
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

from src.graph_costs import enrich_graph
from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.solution_selection import SelectionPolicy


SCENARIO_SUFFIX = {
    "Artan Risk": "increasing",
    "İyileşen Risk": "recovery",
    "Dalgalanan Risk": "fluctuating",
}


def run_simulation(
    hazard,
    scenario_name,
    algorithm,
    risk_weight,
    policy_name,
    threshold,
):

    hazard_prefix = {
        "Yangın": "fire",
        "Sel": "flood",
    }[hazard]

    scenario_id = (
        f"{hazard_prefix}_"
        f"{SCENARIO_SUFFIX[scenario_name]}_v1"
    )

    scenarios = load_all_scenarios()

    scenario = scenarios[scenario_id]

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    graph, distances = create_test_graph()

    baseline = enrich_graph(graph, config)

    engine = MultiHazardEngine(
        MultiHazardConfig()
    )

    policy = (
        SelectionPolicy.ALWAYS_BEST
        if policy_name == "Always Best"
        else SelectionPolicy.THRESHOLD_BASED
    )

    effective_threshold = (
        0.0
        if policy == SelectionPolicy.ALWAYS_BEST
        else threshold
    )

    search = (
        dijkstra_search
        if algorithm == "Dijkstra"
        else astar_search
    )

    previous_path = None
    records = []
    snapshots = []

    for frame in engine.iter_frames(
        scenario,
        distances,
    ):

        snapshot = apply_risk_snapshot(
            baseline,
            config,
            edge_risks=frame["risk_values"],
        )

        result = search(
            snapshot,
            "A",
            "E",
        )

        optimum = reference_optimum(snapshot)

        validate_search(
            snapshot,
            result,
            optimum,
        )

        selected, decision, event, changed = (
            select_path(
                snapshot,
                result,
                previous_path,
                policy,
                effective_threshold,
            )
        )

        validate_selection(
            snapshot,
            selected,
            decision,
            optimum,
            effective_threshold,
        )

        previous_path = selected

        selected_edges = [
            snapshot[u][v][key]
            for u, v, key in (selected or [])
        ]

        distance = (
            sum(
                float(edge["length"])
                for edge in selected_edges
            )
            if selected is not None
            else None
        )

        records.append({
            "step": frame["step"],
            "intensity": frame["intensity"],
            "distance_m": distance,
            "objective": decision.selected_cost,
            "optimal_objective": optimum,
            "objective_gap": decision.objective_gap,
            "runtime_ms": result.runtime_ms,
            "expanded_nodes": result.expanded_nodes,
            "switch": changed,
            "event": event,
            "available": selected is not None,
        })

        snapshots.append({
            "graph": snapshot,
            "selected_path": selected,
            "intensity": frame["intensity"],
        })

    return {
        "scenario_id": scenario_id,
        "algorithm": algorithm,
        "policy": policy_name,
        "records": records,
        "snapshots": snapshots,
        "simulation_only": True,
    }