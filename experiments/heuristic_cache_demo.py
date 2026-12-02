import json
import math

from statistics import median
from time import perf_counter

import networkx as nx

from src.heuristic_cache import GeographicCache

from src.heuristics import (
    create_admissible_heuristic,
)

from experiments.baseline_benchmark import (
    load_baseline_graph,
)


def main():

    graph = load_baseline_graph()

    cache = GeographicCache(graph)

    print("=" * 65)
    print("GEOGRAPHIC CACHE DEMONSTRATION")
    print("=" * 65)

    print(json.dumps(
        cache.summary(),
        indent=4,
    ))

    assert cache.valid

    assert cache.is_compatible(graph)

    assert len(cache.coordinates) == (
        graph.number_of_nodes()
    )

    assert len(cache.edge_distances) == (
        graph.number_of_edges()
    )

    largest_scc = sorted(
        max(
            nx.strongly_connected_components(
                graph
            ),
            key=len,
        )
    )

    targets = largest_scc[::70][:10]

    original_times = []
    cached_times = []

    checked_nodes = 0

    maximum_difference = 0.0

    for target in targets:

        start = perf_counter()

        original, original_factor = (
            create_admissible_heuristic(
                graph, target
            )
        )

        original_times.append(
            (perf_counter() - start) * 1000
        )

        start = perf_counter()

        optimized, optimized_factor = (
            cache.create_heuristic(
                graph, target
            )
        )

        cached_times.append(
            (perf_counter() - start) * 1000
        )

        assert math.isclose(
            original_factor,
            optimized_factor,
            rel_tol=1e-9,
            abs_tol=1e-12,
        )

        for node in graph.nodes():

            old_value = original(node)
            new_value = optimized(node)

            difference = abs(
                old_value - new_value
            )

            maximum_difference = max(
                maximum_difference,
                difference,
            )

            assert math.isclose(
                old_value,
                new_value,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )

            checked_nodes += 1

        assert optimized(target) == 0.0

    original_median = median(
        original_times
    )

    cached_median = median(
        cached_times
    )

    print("\nHEURISTIC COMPARISON")

    print("Targets:", len(targets))

    print(
        "Checked heuristic values:",
        checked_nodes,
    )

    print(
        "Maximum heuristic difference:",
        maximum_difference,
    )

    print(
        "Original initialization (ms):",
        original_median,
    )

    print(
        "Cached initialization (ms):",
        cached_median,
    )

    print(
        "Preprocessing (ms):",
        cache.preprocessing_ms,
    )

    if cached_median > 0:

        print(
            "Initialization speedup:",
            original_median / cached_median,
        )

    print("\nGeographic cache demo: PASSED")


if __name__ == "__main__":
    main()