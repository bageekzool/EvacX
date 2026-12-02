import json

import networkx as nx

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.dijkstra import dijkstra_search


def main():

    graph = nx.MultiDiGraph()

    edges = [
        ("S", "A", 400),
        ("S", "B", 200),
        ("B", "A", 100),
        ("A", "C", 300),
        ("B", "C", 500),
        ("B", "Q", 800),
        ("C", "Q", 100),
    ]

    for u, v, length in edges:

        graph.add_edge(
            u,
            v,
            length=float(length),
        )

    config = OptimizationConfig(
        distance_weight=1.0,
        risk_weight=0.0,
        distance_reference_m=100.0,
    )

    graph = enrich_graph(
        graph,
        config,
    )

    result = dijkstra_search(
        graph,
        "S",
        "Q",
    )

    print("=" * 60)
    print("CUSTOM DIJKSTRA DEMONSTRATION")
    print("=" * 60)

    print(
        json.dumps(
            result.to_dict(),
            indent=4,
        )
    )

    reference_cost = nx.dijkstra_path_length(
        graph,
        "S",
        "Q",
        weight="combined_cost",
    )

    print("\nNetworkX reference:", reference_cost)

    assert result.found

    assert result.node_path == [
        "S", "B", "A", "C", "Q"
    ]

    assert result.total_distance_m == 700.0

    assert result.total_combined_cost == 7.0

    assert result.total_combined_cost == (
        reference_cost
    )

    print("\nDijkstra demonstration: PASSED")


if __name__ == "__main__":
    main()