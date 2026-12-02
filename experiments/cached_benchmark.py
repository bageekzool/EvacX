import json
import math

from pathlib import Path
from statistics import median

import networkx as nx
import pandas as pd

from src.dijkstra import dijkstra_search
from src.astar import astar_search

from src.heuristic_cache import GeographicCache

from src.graph_costs import create_feasible_graph

from experiments.baseline_benchmark import (
    load_baseline_graph,
    generate_test_pairs,
    validate_route,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

REPETITIONS = 5


def main():

    graph = load_baseline_graph()

    feasible = create_feasible_graph(
        graph
    )

    pairs = generate_test_pairs(feasible)

    cache = GeographicCache(graph)

    assert cache.valid
    assert cache.is_compatible(graph)

    algorithms = {

        "dijkstra": lambda s, t:
            dijkstra_search(graph, s, t),

        "astar_original": lambda s, t:
            astar_search(graph, s, t),

        "astar_cached": lambda s, t:
            astar_search(
                graph,
                s,
                t,
                geographic_cache=cache,
            ),
    }

    names = list(algorithms)

    rows = []

    print("=" * 70)
    print("OPTIMIZED ROUTING ENGINE BENCHMARK")
    print("=" * 70)

    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())
    print("Cases:", len(pairs))
    print("Repetitions:", REPETITIONS)

    print(
        "Preprocessing (ms):",
        cache.preprocessing_ms,
    )

    # Warm-up
    for search in algorithms.values():

        search(*pairs[0])

    for case_id, (source, target) in enumerate(
        pairs, start=1
    ):

        reference = nx.dijkstra_path_length(
            feasible,
            source,
            target,
            weight="combined_cost",
        )

        timings = {
            name: [] for name in names
        }

        outputs = {}

        for repetition in range(REPETITIONS):

            # Rotate execution order.
            offset = (
                case_id + repetition
            ) % len(names)

            order = (
                names[offset:]
                + names[:offset]
            )

            for name in order:

                result = algorithms[name](
                    source, target
                )

                assert result.found, (
                    case_id, name
                )

                assert validate_route(
                    graph,
                    result,
                    source,
                    target,
                ), (case_id, name)

                assert math.isclose(
                    result.total_combined_cost,
                    reference,
                    rel_tol=1e-9,
                    abs_tol=1e-9,
                ), (case_id, name)

                timings[name].append(
                    result.runtime_ms
                )

                outputs[name] = result

        row = {

            "case_id": case_id,
            "source": source,
            "target": target,
            "reference_cost": reference,
        }

        for name in names:

            result = outputs[name]

            row[f"{name}_runtime_ms"] = (
                median(timings[name])
            )

            row[f"{name}_expanded"] = (
                result.expanded_nodes
            )

            row[f"{name}_examined_edges"] = (
                result.relaxed_edges
            )

            row[f"{name}_cost"] = (
                result.total_combined_cost
            )

            row[f"{name}_distance_m"] = (
                result.total_distance_m
            )

        rows.append(row)

        if case_id % 10 == 0:

            print(
                f"Completed {case_id}/"
                f"{len(pairs)}"
            )

    results = pd.DataFrame(rows)

    summary = {

        "cases": len(pairs),

        "repetitions": REPETITIONS,

        "measured_searches": (
            len(pairs)
            * REPETITIONS
            * len(names)
        ),

        "preprocessing_ms":
            cache.preprocessing_ms,

        "all_routes_valid": True,

        "all_objective_checks_passed": True,

        "constraint_violations": 0,
    }

    for name in names:

        summary[name] = {

            "mean_runtime_ms": float(
                results[
                    f"{name}_runtime_ms"
                ].mean()
            ),

            "median_runtime_ms": float(
                results[
                    f"{name}_runtime_ms"
                ].median()
            ),

            "mean_expanded_nodes": float(
                results[
                    f"{name}_expanded"
                ].mean()
            ),

            "mean_examined_edges": float(
                results[
                    f"{name}_examined_edges"
                ].mean()
            ),
        }

    dijkstra_time = summary[
        "dijkstra"
    ]["mean_runtime_ms"]

    original_time = summary[
        "astar_original"
    ]["mean_runtime_ms"]

    cached_time = summary[
        "astar_cached"
    ]["mean_runtime_ms"]

    summary["original_to_cached_speedup"] = (
        original_time / cached_time
    )

    summary["runtime_reduction_percent"] = (
        100
        * (original_time - cached_time)
        / original_time
    )

    summary["cached_faster_than_original_cases"] = (
        int(
            (
                results["astar_cached_runtime_ms"]
                < results["astar_original_runtime_ms"]
            ).sum()
        )
    )

    summary["cached_faster_than_dijkstra_cases"] = (
        int(
            (
                results["astar_cached_runtime_ms"]
                < results["dijkstra_runtime_ms"]
            ).sum()
        )
    )

    summary["cached_mean_runtime_with_preprocessing"] = (
        cached_time
        + cache.preprocessing_ms / len(pairs)
    )

    summary["maximum_objective_difference"] = (
        float(
            (
                results["astar_original_cost"]
                - results["astar_cached_cost"]
            ).abs().max()
        )
    )

    summary["benchmark_passed"] = True

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR
        / "cached_benchmark_results.csv"
    )

    json_path = (
        REPORT_DIR
        / "cached_benchmark_summary.json"
    )

    results.to_csv(
        csv_path,
        index=False,
    )

    with json_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
        )

    print("\nBENCHMARK SUMMARY")

    print(json.dumps(
        summary,
        indent=4,
    ))

    print("\nSaved:", csv_path)
    print("Saved:", json_path)

    print("\nCached benchmark: PASSED")


if __name__ == "__main__":
    main()