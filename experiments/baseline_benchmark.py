import json
import math
import random

from pathlib import Path
from statistics import median, mean

import networkx as nx
import pandas as pd

from src.map_loader import load_config

from src.graph_costs import (
    load_enriched_graph,
    create_feasible_graph,
)

from src.dijkstra import dijkstra_search
from src.astar import astar_search


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

SEED = 42
NUMBER_OF_CASES = 100
REPETITIONS = 5


def load_baseline_graph():

    config = load_config()

    path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / f'{config["map_id"]}_baseline.graphml'
    )

    if not path.is_file():

        raise FileNotFoundError(path)

    return load_enriched_graph(path)


def generate_test_pairs(graph):

    largest_scc = sorted(
        max(
            nx.strongly_connected_components(graph),
            key=len,
        )
    )

    rng = random.Random(SEED)

    pairs = []
    used = set()

    while len(pairs) < NUMBER_OF_CASES:

        source, target = rng.sample(
            largest_scc, 2
        )

        pair = (source, target)

        if pair in used:
            continue

        pairs.append(pair)
        used.add(pair)

    return pairs


def validate_route(
    graph,
    result,
    source,
    target,
):

    if not result.found:
        return False

    if not result.node_path:
        return False

    if result.node_path[0] != source:
        return False

    if result.node_path[-1] != target:
        return False

    if len(result.edge_path) != (
        len(result.node_path) - 1
    ):
        return False

    if len(set(result.node_path)) != (
        len(result.node_path)
    ):
        return False

    total_cost = 0.0

    balance = dict.fromkeys(
        graph.nodes(), 0
    )

    for index, (u, v, key) in enumerate(
        result.edge_path
    ):

        if not graph.has_edge(u, v, key):
            return False

        if result.node_path[index] != u:
            return False

        if result.node_path[index + 1] != v:
            return False

        data = graph[u][v][key]

        if data["feasible"] is not True:
            return False

        if data["is_open"] is not True:
            return False

        total_cost += data["combined_cost"]

        balance[u] += 1
        balance[v] -= 1

    for node, value in balance.items():

        expected = (
            1 if node == source
            else -1 if node == target
            else 0
        )

        if value != expected:
            return False

    return math.isclose(
        total_cost,
        result.total_combined_cost,
        rel_tol=1e-9,
        abs_tol=1e-9,
    )


def benchmark_case(
    graph,
    source,
    target,
    case_id,
):

    dijkstra_times = []
    astar_times = []

    dijkstra = None
    astar = None

    for repetition in range(REPETITIONS):

        # Alternate execution order.
        if repetition % 2 == 0:

            dijkstra = dijkstra_search(
                graph, source, target
            )

            astar = astar_search(
                graph, source, target
            )

        else:

            astar = astar_search(
                graph, source, target
            )

            dijkstra = dijkstra_search(
                graph, source, target
            )

        dijkstra_times.append(
            dijkstra.runtime_ms
        )

        astar_times.append(
            astar.runtime_ms
        )

    return (
        dijkstra,
        astar,
        median(dijkstra_times),
        median(astar_times),
    )


def main():

    graph = load_baseline_graph()

    feasible_graph = create_feasible_graph(
        graph
    )

    pairs = generate_test_pairs(
        feasible_graph
    )

    rows = []

    print("=" * 72)
    print("REAL ROAD NETWORK BASELINE BENCHMARK")
    print("=" * 72)

    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())
    print("Test cases:", NUMBER_OF_CASES)
    print("Repetitions:", REPETITIONS)
    print("Random seed:", SEED)

    # Warm-up, excluded from recorded timings.
    warm_source, warm_target = pairs[0]

    dijkstra_search(
        graph, warm_source, warm_target
    )

    astar_search(
        graph, warm_source, warm_target
    )

    for case_id, (source, target) in enumerate(
        pairs, start=1
    ):

        (
            dijkstra,
            astar,
            dijkstra_runtime,
            astar_runtime,
        ) = benchmark_case(
            graph,
            source,
            target,
            case_id,
        )

        reference_cost = nx.dijkstra_path_length(
            feasible_graph,
            source,
            target,
            weight="combined_cost",
        )

        dijkstra_valid = validate_route(
            graph,
            dijkstra,
            source,
            target,
        )

        astar_valid = validate_route(
            graph,
            astar,
            source,
            target,
        )

        dijkstra_optimal = (
            dijkstra.found
            and math.isclose(
                dijkstra.total_combined_cost,
                reference_cost,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
        )

        astar_optimal = (
            astar.found
            and math.isclose(
                astar.total_combined_cost,
                reference_cost,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
        )

        rows.append({

            "case_id": case_id,

            "source": source,
            "target": target,

            "reference_cost": reference_cost,

            "dijkstra_found": dijkstra.found,
            "astar_found": astar.found,

            "dijkstra_cost":
                dijkstra.total_combined_cost,

            "astar_cost":
                astar.total_combined_cost,

            "dijkstra_distance_m":
                dijkstra.total_distance_m,

            "astar_distance_m":
                astar.total_distance_m,

            "dijkstra_expanded":
                dijkstra.expanded_nodes,

            "astar_expanded":
                astar.expanded_nodes,

            "dijkstra_examined_edges":
                dijkstra.relaxed_edges,

            "astar_examined_edges":
                astar.relaxed_edges,

            "dijkstra_runtime_ms":
                dijkstra_runtime,

            "astar_runtime_ms":
                astar_runtime,

            "dijkstra_valid":
                dijkstra_valid,

            "astar_valid":
                astar_valid,

            "dijkstra_optimal":
                dijkstra_optimal,

            "astar_optimal":
                astar_optimal,
        })

        if case_id % 10 == 0:

            print(
                f"Completed {case_id}/"
                f"{NUMBER_OF_CASES}"
            )

    results = pd.DataFrame(rows)

    valid_count = int(
        (
            results["dijkstra_valid"]
            & results["astar_valid"]
        ).sum()
    )

    optimal_count = int(
        (
            results["dijkstra_optimal"]
            & results["astar_optimal"]
        ).sum()
    )

    dijkstra_expanded = float(
        results["dijkstra_expanded"].mean()
    )

    astar_expanded = float(
        results["astar_expanded"].mean()
    )

    summary = {

        "cases": NUMBER_OF_CASES,
        "repetitions": REPETITIONS,
        "seed": SEED,

        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),

        "dijkstra_success_count": int(
            results["dijkstra_found"].sum()
        ),

        "astar_success_count": int(
            results["astar_found"].sum()
        ),

        "both_valid_count": valid_count,

        "both_optimal_count": optimal_count,

        "dijkstra_constraint_violations":
            NUMBER_OF_CASES - int(
                results["dijkstra_valid"].sum()
            ),

        "astar_constraint_violations":
            NUMBER_OF_CASES - int(
                results["astar_valid"].sum()
            ),

        "mean_dijkstra_expanded":
            dijkstra_expanded,

        "mean_astar_expanded":
            astar_expanded,

        "expanded_node_reduction_percent":
            100 * (
                dijkstra_expanded - astar_expanded
            ) / dijkstra_expanded,

        "mean_dijkstra_examined_edges": float(
            results[
                "dijkstra_examined_edges"
            ].mean()
        ),

        "mean_astar_examined_edges": float(
            results[
                "astar_examined_edges"
            ].mean()
        ),

        "mean_dijkstra_runtime_ms": float(
            results[
                "dijkstra_runtime_ms"
            ].mean()
        ),

        "mean_astar_runtime_ms": float(
            results[
                "astar_runtime_ms"
            ].mean()
        ),

        "median_dijkstra_runtime_ms": float(
            results[
                "dijkstra_runtime_ms"
            ].median()
        ),

        "median_astar_runtime_ms": float(
            results[
                "astar_runtime_ms"
            ].median()
        ),

        "astar_fewer_expanded_cases": int(
            (
                results["astar_expanded"]
                < results["dijkstra_expanded"]
            ).sum()
        ),

        "astar_faster_cases": int(
            (
                results["astar_runtime_ms"]
                < results["dijkstra_runtime_ms"]
            ).sum()
        ),

        "maximum_objective_difference": float(
            (
                results["dijkstra_cost"]
                - results["astar_cost"]
            ).abs().max()
        ),
    }

    summary["benchmark_passed"] = (
        valid_count == NUMBER_OF_CASES
        and optimal_count == NUMBER_OF_CASES
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR
        / "baseline_benchmark_results.csv"
    )

    json_path = (
        REPORT_DIR
        / "baseline_benchmark_summary.json"
    )

    results.to_csv(
        csv_path,
        index=False,
    )

    with json_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
        )

    print("\n" + "=" * 72)
    print("BENCHMARK SUMMARY")
    print("=" * 72)

    for key, value in summary.items():

        if isinstance(value, float):

            print(f"{key:42}: {value:.8f}")

        else:

            print(f"{key:42}: {value}")

    print("\nResults saved:")
    print(csv_path)
    print(json_path)

    if not summary["benchmark_passed"]:

        raise SystemExit(
            "Baseline benchmark: FAILED"
        )

    print("\nBaseline benchmark: PASSED")


if __name__ == "__main__":
    main()