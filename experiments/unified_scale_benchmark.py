import json
import math
import random
import statistics
import time

from pathlib import Path

import networkx as nx

from src.simulation_network import create_simulation_network

from src.graph_costs import (
    enrich_graph,
    load_enriched_graph,
)

from src.optimization_model import load_optimization_config

from src.dijkstra import dijkstra_search
from src.astar import astar_search

from src.heuristic_cache import GeographicCache
from src.route_evaluator import evaluate_route


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT / "reports" / "tables"
    / "unified_scale_benchmark.json"
)

SEED = 42
NUMBER_OF_CASES = 20
REPETITIONS = 3


def load_networks():

    config = load_optimization_config()

    small = enrich_graph(
        create_simulation_network(
            rows=20,
            columns=20,
            spacing=100.0,
            seed=SEED,
        ),
        config,
    )

    medium = load_enriched_graph(
        ROOT / "data" / "processed"
        / "kirsehir_merkez_v1_baseline.graphml"
    )

    large = load_enriched_graph(
        ROOT / "data" / "processed"
        / "kirsehir_city_v2_baseline.graphml"
    )

    return [
        ("small", small, False),
        ("medium", medium, True),
        ("large", large, True),
    ]


def generate_pairs(graph):

    component = max(
        nx.strongly_connected_components(graph),
        key=len,
    )

    nodes = sorted(component)

    rng = random.Random(SEED)

    pairs = set()

    while len(pairs) < NUMBER_OF_CASES:

        pairs.add(tuple(rng.sample(nodes, 2)))

    return sorted(pairs)


def benchmark_network(name, graph, geographic):

    assert all(
        data["feasible"] is True
        and float(data["risk"]) == 0.0
        for _, _, _, data
        in graph.edges(keys=True, data=True)
    )

    cache = None
    cache_setup_ms = 0.0

    if geographic:

        started = time.perf_counter()

        cache = GeographicCache(graph)

        cache_setup_ms = (
            time.perf_counter() - started
        ) * 1000

    measurements = {
        "Dijkstra": [],
        "A*": [],
    }

    maximum_error = 0.0

    pairs = generate_pairs(graph)

    for index, (source, target) in enumerate(pairs):

        reference = nx.shortest_path_length(
            graph,
            source=source,
            target=target,
            weight="combined_cost",
        )

        local = {
            "Dijkstra": [],
            "A*": [],
        }

        for repetition in range(REPETITIONS):

            order = ["Dijkstra", "A*"]

            if (index + repetition) % 2:
                order.reverse()

            for algorithm in order:

                started = time.perf_counter()

                if algorithm == "Dijkstra":

                    result = dijkstra_search(
                        graph, source, target
                    )

                else:

                    result = astar_search(
                        graph,
                        source,
                        target,
                        geographic_cache=cache,
                    )

                runtime_ms = (
                    time.perf_counter() - started
                ) * 1000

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
                    result.total_combined_cost
                    - reference
                )

                maximum_error = max(
                    maximum_error, error
                )

                assert math.isclose(
                    result.total_combined_cost,
                    reference,
                    rel_tol=1e-9,
                    abs_tol=1e-9,
                )

                local[algorithm].append({
                    "runtime_ms": runtime_ms,
                    "expanded_nodes":
                        result.expanded_nodes,
                })

        for algorithm, records in local.items():

            measurements[algorithm].append({
                "runtime_ms": statistics.median(
                    r["runtime_ms"]
                    for r in records
                ),
                "expanded_nodes": statistics.mean(
                    r["expanded_nodes"]
                    for r in records
                ),
            })

    algorithms = {}

    for algorithm, records in measurements.items():

        algorithms[algorithm] = {
            "validated_cases": len(records),
            "total_searches":
                len(records) * REPETITIONS,
            "mean_runtime_ms": statistics.mean(
                r["runtime_ms"]
                for r in records
            ),
            "runtime_std_ms": statistics.stdev(
                r["runtime_ms"]
                for r in records
            ),
            "mean_expanded_nodes": statistics.mean(
                r["expanded_nodes"]
                for r in records
            ),
        }

    summary = {
        "scale": name,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "geographic_network": geographic,
        "astar_heuristic": (
            "cached_geographic"
            if geographic else "zero"
        ),
        "cache_setup_ms": cache_setup_ms,
        "maximum_objective_error": maximum_error,
        "algorithms": algorithms,
        "validation_passed": True,
    }

    print("=" * 60)
    print(json.dumps(summary, indent=2))
    print("Scale validation: PASSED")

    return summary


def main():

    records = [
        benchmark_network(name, graph, geographic)
        for name, graph, geographic
        in load_networks()
    ]

    total_searches = (
        len(records)
        * NUMBER_OF_CASES
        * REPETITIONS
        * 2
    )

    assert len(records) == 3
    assert total_searches == 360

    summary = {
        "experiment": "unified_scale_benchmark",
        "seed": SEED,
        "problem_scales": len(records),
        "cases_per_scale": NUMBER_OF_CASES,
        "repetitions": REPETITIONS,
        "total_cases":
            len(records) * NUMBER_OF_CASES,
        "total_searches": total_searches,
        "reference_method": "NetworkX",
        "risk_conditions": "baseline_zero_risk",
        "simulation_only": True,
        "route_geometry_exported": False,
        "validation_passed": True,
        "records": records,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("=" * 60)
    print("UNIFIED SCALE BENCHMARK")
    print("Problem scales: 3")
    print("Total cases: 60")
    print("Total searches:", total_searches)
    print("Validation: PASSED")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
