import json
import math
import random

from pathlib import Path
from collections import defaultdict

import networkx as nx
import pandas as pd

from src.optimization_model import OptimizationConfig
from src.graph_costs import enrich_graph, create_feasible_graph
from src.scenario_loader import load_scenarios
from src.simulation_engine import SimulationEngine
from src.heuristic_cache import GeographicCache
from src.dijkstra import dijkstra_search
from src.astar import astar_search

from experiments.spatial_risk_demo import (
    create_synthetic_graph,
)

from experiments.baseline_benchmark import (
    validate_route,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

SEED = 42
NUMBER_OF_PAIRS = 10


def generate_pairs(graph):

    nodes = sorted(graph.nodes())

    candidates = [
        (source, target)
        for source in nodes
        for target in nodes
        if source != target
    ]

    rng = random.Random(SEED)

    return rng.sample(
        candidates,
        NUMBER_OF_PAIRS,
    )


def validate_snapshot(graph, baseline, config):

    assert set(graph.nodes()) == set(
        baseline.nodes()
    )

    assert set(graph.edges(keys=True)) == set(
        baseline.edges(keys=True)
    )

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        risk = float(data["risk"])

        length = float(data["length"])

        assert 0.0 <= risk <= 1.0

        assert length == baseline[u][v][key]["length"]

        distance_cost = (
            length / config.distance_reference_m
        )

        risk_cost = distance_cost * risk

        expected_cost = (
            config.distance_weight * distance_cost
            + config.risk_weight * risk_cost
        )

        expected_feasible = (
            data["is_open"]
            and risk <= config.maximum_edge_risk
        )

        assert data["feasible"] is expected_feasible

        assert math.isclose(
            data["distance_cost"],
            distance_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )

        assert math.isclose(
            data["risk_cost"],
            risk_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )

        assert math.isclose(
            data["combined_cost"],
            expected_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )


def validate_solution(
    graph,
    result,
    source,
    target,
    reference,
    config,
):

    expected_found = reference is not None

    assert result.found == expected_found

    if not expected_found:

        assert result.node_path == []
        assert result.edge_path == []

        return None

    assert validate_route(
        graph,
        result,
        source,
        target,
    )

    assert math.isclose(
        result.total_combined_cost,
        reference,
        rel_tol=1e-9,
        abs_tol=1e-9,
    )

    for u, v, key in result.edge_path:

        data = graph[u][v][key]

        assert data["is_open"] is True

        assert data["risk"] <= (
            config.maximum_edge_risk
        )

    return abs(
        result.total_combined_cost
        - reference
    )


def main():

    config = OptimizationConfig()

    baseline = enrich_graph(
        create_synthetic_graph(),
        config,
    )

    original = baseline.copy()

    scenarios = load_scenarios()

    pairs = generate_pairs(baseline)

    engine = SimulationEngine(
        baseline_graph=baseline,
        config=config,
        center_latitude=0.0045,
        center_longitude=0.0045,
        radius_m=300.0,
    )

    cache = GeographicCache(baseline)

    assert cache.valid
    assert cache.is_compatible(baseline)

    rows = []
    snapshot_rows = []

    previous_paths = {}

    route_change_counts = defaultdict(int)
    feasibility_change_counts = defaultdict(int)

    previous_feasibility = {}

    print("=" * 70)
    print("TEMPORAL OPTIMIZATION BENCHMARK")
    print("=" * 70)

    print("Nodes:", baseline.number_of_nodes())
    print("Edges:", baseline.number_of_edges())
    print("Scenarios:", len(scenarios))
    print("OD pairs:", len(pairs))
    print("Random seed:", SEED)

    for scenario in scenarios.values():

        scenario_id = scenario.scenario_id

        print("\nSCENARIO:", scenario_id)
        print("-" * 70)

        for snapshot in engine.iter_snapshots(scenario):

            graph = snapshot.graph

            validate_snapshot(
                graph,
                baseline,
                config,
            )

            assert cache.is_compatible(graph)

            feasible_graph = create_feasible_graph(
                graph
            )

            current_feasibility = {
                (u, v, key): data["feasible"]
                for u, v, key, data in graph.edges(
                    keys=True,
                    data=True,
                )
            }

            newly_infeasible = 0
            newly_feasible = 0

            if scenario_id in previous_feasibility:

                old_state = previous_feasibility[
                    scenario_id
                ]

                for edge, current in (
                    current_feasibility.items()
                ):

                    previous = old_state[edge]

                    if previous and not current:
                        newly_infeasible += 1

                    if not previous and current:
                        newly_feasible += 1

            previous_feasibility[scenario_id] = (
                current_feasibility
            )

            feasibility_change_counts[
                "newly_infeasible"
            ] += newly_infeasible

            feasibility_change_counts[
                "newly_feasible"
            ] += newly_feasible

            reachable_pairs = 0
            unreachable_pairs = 0
            current_route_changes = 0

            for case_id, (source, target) in enumerate(
                pairs,
                start=1,
            ):

                try:

                    reference = nx.dijkstra_path_length(
                        feasible_graph,
                        source,
                        target,
                        weight="combined_cost",
                    )

                    reachable_pairs += 1

                except nx.NetworkXNoPath:

                    reference = None
                    unreachable_pairs += 1

                algorithms = [
                    (
                        "Dijkstra",
                        lambda: dijkstra_search(
                            graph,
                            source,
                            target,
                        ),
                    ),
                    (
                        "A* Original",
                        lambda: astar_search(
                            graph,
                            source,
                            target,
                        ),
                    ),
                    (
                        "A* Cached",
                        lambda: astar_search(
                            graph,
                            source,
                            target,
                            geographic_cache=cache,
                        ),
                    ),
                ]

                offset = (
                    snapshot.step + case_id
                ) % len(algorithms)

                algorithms = (
                    algorithms[offset:]
                    + algorithms[:offset]
                )

                for name, search in algorithms:

                    result = search()

                    error = validate_solution(
                        graph,
                        result,
                        source,
                        target,
                        reference,
                        config,
                    )

                    path_key = (
                        scenario_id,
                        case_id,
                        name,
                    )

                    current_path = (
                        tuple(result.edge_path)
                        if result.found else None
                    )

                    route_changed = False

                    if path_key in previous_paths:

                        route_changed = (
                            previous_paths[path_key]
                            != current_path
                        )

                    previous_paths[path_key] = (
                        current_path
                    )

                    if route_changed:

                        route_change_counts[name] += 1

                        if name == "Dijkstra":
                            current_route_changes += 1

                    rows.append({
                        "scenario_id": scenario_id,
                        "step": snapshot.step,
                        "intensity": snapshot.intensity,
                        "case_id": case_id,
                        "source": str(source),
                        "target": str(target),
                        "algorithm": name,
                        "found": result.found,
                        "reference_cost": reference,
                        "objective_cost":
                            result.total_combined_cost,
                        "objective_error": error,
                        "distance_m":
                            result.total_distance_m,
                        "maximum_risk":
                            result.maximum_risk,
                        "runtime_ms":
                            result.runtime_ms,
                        "expanded_nodes":
                            result.expanded_nodes,
                        "examined_edges":
                            result.relaxed_edges,
                        "route_changed":
                            route_changed,
                        "validation_passed": True,
                    })

            snapshot_record = snapshot.to_record()

            snapshot_record.update({
                "reachable_pairs": reachable_pairs,
                "unreachable_pairs": unreachable_pairs,
                "newly_infeasible_edges":
                    newly_infeasible,
                "newly_feasible_edges":
                    newly_feasible,
                "dijkstra_route_changes":
                    current_route_changes,
            })

            snapshot_rows.append(snapshot_record)

            print(
                f"Step={snapshot.step} | "
                f"I={snapshot.intensity:.2f} | "
                f"Reachable={reachable_pairs:2d}/10 | "
                f"New infeasible={newly_infeasible:2d} | "
                f"Recovered={newly_feasible:2d} | "
                f"Path changes={current_route_changes:2d}"
            )

    assert nx.utils.graphs_equal(
        baseline,
        original,
    )

    assert nx.utils.graphs_equal(
        engine.baseline_graph(),
        original,
    )

    results = pd.DataFrame(rows)

    snapshots = pd.DataFrame(snapshot_rows)

    expected_snapshots = sum(
        len(scenario.intensities)
        for scenario in scenarios.values()
    )

    expected_searches = (
        expected_snapshots
        * NUMBER_OF_PAIRS
        * 3
    )

    assert len(snapshots) == expected_snapshots

    assert len(results) == expected_searches

    algorithm_summary = {}

    for name, group in results.groupby(
        "algorithm"
    ):

        algorithm_summary[name] = {
            "searches": int(len(group)),

            "found": int(
                group["found"].sum()
            ),

            "not_found": int(
                (~group["found"]).sum()
            ),

            "mean_runtime_ms": float(
                group["runtime_ms"].mean()
            ),

            "mean_expanded_nodes": float(
                group["expanded_nodes"].mean()
            ),

            "mean_examined_edges": float(
                group["examined_edges"].mean()
            ),

            "route_changes": int(
                route_change_counts[name]
            ),
        }

    errors = results[
        "objective_error"
    ].dropna()

    summary = {
        "network_type": "synthetic_grid",
        "network_nodes":
            baseline.number_of_nodes(),
        "network_edges":
            baseline.number_of_edges(),
        "scenario_count":
            len(scenarios),
        "total_snapshots":
            len(snapshots),
        "pairs_per_snapshot":
            NUMBER_OF_PAIRS,
        "optimization_cases":
            len(snapshots) * NUMBER_OF_PAIRS,
        "measured_searches":
            len(results),
        "maximum_objective_error":
            float(errors.max())
            if not errors.empty else None,
        "constraint_violations": 0,
        "feasibility_transitions": {
            "newly_infeasible": int(
                feasibility_change_counts[
                    "newly_infeasible"
                ]
            ),
            "newly_feasible": int(
                feasibility_change_counts[
                    "newly_feasible"
                ]
            ),
        },
        "algorithms": algorithm_summary,
        "all_reference_checks_passed": True,
        "baseline_preserved": True,
        "simulation_only": True,
        "vehicle_movement_simulated": False,
        "benchmark_passed": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results.to_csv(
        REPORT_DIR
        / "temporal_optimization_searches.csv",
        index=False,
    )

    snapshots.to_csv(
        REPORT_DIR
        / "temporal_optimization_snapshots.csv",
        index=False,
    )

    with (
        REPORT_DIR
        / "temporal_optimization_summary.json"
    ).open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL BENCHMARK SUMMARY")

    print(json.dumps(
        summary,
        indent=4,
    ))

    print(
        "\nTemporal optimization benchmark: PASSED"
    )


if __name__ == "__main__":
    main()