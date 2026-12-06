import json
import math
import random
import statistics

from pathlib import Path

import networkx as nx

from app.components.map_view import load_reference_graph

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.heuristic_cache import GeographicCache

from src.route_evaluator import evaluate_route


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT
    / "reports"
    / "tables"
    / "geographic_optimization_benchmark.json"
)

SEED = 42
NUMBER_OF_CASES = 100


def main():

    graph = load_reference_graph()

    component = max(
        nx.strongly_connected_components(graph),
        key=len,
    )

    nodes = sorted(component)

    rng = random.Random(SEED)

    cache = GeographicCache(graph)

    pairs = set()

    while len(pairs) < NUMBER_OF_CASES:

        source, target = rng.sample(nodes, 2)

        pairs.add((source, target))

    pairs = sorted(pairs)

    feasible_graph = graph.copy()

    infeasible_edges = [
        (u, v, key)
        for u, v, key, data in graph.edges(
            keys=True,
            data=True,
        )
        if data["feasible"] is not True
    ]

    feasible_graph.remove_edges_from(infeasible_edges)

    measurements = {
        "Dijkstra": [],
        "A* Cached": [],
    }

    objective_errors = []

    for index, (source, target) in enumerate(
        pairs,
        start=1,
    ):

        reference = nx.shortest_path_length(
            feasible_graph,
            source=source,
            target=target,
            weight="combined_cost",
        )

        if index % 2:

            dijkstra = dijkstra_search(
                graph, source, target
            )

            astar = astar_search(
                graph, source, target,
                geographic_cache=cache,
            )

        else:

            astar = astar_search(
                graph, source, target,
                geographic_cache=cache,
            )

            dijkstra = dijkstra_search(
                graph, source, target
            )

        results = {
            "Dijkstra": dijkstra,
            "A* Cached": astar,
        }

        for name, result in results.items():

            assert result.found

            evaluation = evaluate_route(
                graph,
                source,
                target,
                result.edge_path,
            )

            assert evaluation.valid
            assert evaluation.feasible

            error = abs(
                result.total_combined_cost - reference
            )

            assert math.isclose(
                result.total_combined_cost,
                reference,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )

            objective_errors.append(error)

            measurements[name].append({
                "objective": result.total_combined_cost,
                "runtime_ms": result.runtime_ms,
                "expanded_nodes": result.expanded_nodes,
            })

        if index % 10 == 0:

            print(
                f"Cases: {index}/{NUMBER_OF_CASES}",
                "| Validation: PASS",
            )

    algorithms = {}

    for name, records in measurements.items():

        algorithms[name] = {
            "validated_cases": len(records),

            "mean_objective": statistics.mean(
                r["objective"]
                for r in records
            ),

            "mean_runtime_ms": statistics.mean(
                r["runtime_ms"]
                for r in records
            ),

            "median_runtime_ms": statistics.median(
                r["runtime_ms"]
                for r in records
            ),

            "mean_expanded_nodes": statistics.mean(
                r["expanded_nodes"]
                for r in records
            ),
        }

    dijkstra_nodes = algorithms[
        "Dijkstra"
    ]["mean_expanded_nodes"]

    astar_nodes = algorithms[
        "A* Cached"
    ]["mean_expanded_nodes"]

    reduction = 100 * (
        1 - astar_nodes / dijkstra_nodes
    )

    summary = {
        "experiment": "geographic_baseline_benchmark",
        "seed": SEED,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "largest_strong_component": len(component),
        "test_cases": NUMBER_OF_CASES,
        "total_searches": NUMBER_OF_CASES * 2,
        "maximum_objective_error": max(objective_errors),
        "expanded_nodes_reduction_percent": reduction,
        "algorithms": algorithms,
        "failed_cases": 0,
        "disaster_conditions_tested": False,
        "simulation_only": True,
        "route_geometry_exported": False,
        "validation_passed": True,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 60)
    print("GEOGRAPHIC OPTIMIZATION BENCHMARK")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
