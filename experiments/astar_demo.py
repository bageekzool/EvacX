import json
import math

import networkx as nx

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.heuristics import (
    haversine_distance,
    create_admissible_heuristic,
)

from src.dijkstra import dijkstra_search

from src.astar import astar_search


def create_demo_graph():

    graph = nx.MultiDiGraph(
        crs="epsg:4326"
    )

    size = 10

    for row in range(size):

        for col in range(size):

            graph.add_node(
                (row, col),
                y=row * 0.001,
                x=col * 0.001,
            )

    for row in range(size):

        for col in range(size):

            u = (row, col)

            neighbors = [
                (row + 1, col),
                (row - 1, col),
                (row, col + 1),
                (row, col - 1),
            ]

            for v in neighbors:

                if v not in graph:
                    continue

                length = haversine_distance(
                    graph.nodes[u]["y"],
                    graph.nodes[u]["x"],
                    graph.nodes[v]["y"],
                    graph.nodes[v]["x"],
                )

                graph.add_edge(
                    u,
                    v,
                    length=length,
                )

    return graph


def main():

    config = OptimizationConfig()

    graph = enrich_graph(
        create_demo_graph(),
        config,
    )

    source = (0, 0)
    target = (9, 9)

    heuristic, factor = (
        create_admissible_heuristic(
            graph,
            target,
        )
    )

    dijkstra_result = dijkstra_search(
        graph,
        source,
        target,
    )

    astar_result = astar_search(
        graph,
        source,
        target,
    )

    reference_cost = nx.dijkstra_path_length(
        graph,
        source,
        target,
        weight="combined_cost",
    )

    print("=" * 65)
    print("CUSTOM A* DEMONSTRATION")
    print("=" * 65)

    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    print(
        "Heuristic factor:",
        factor,
    )

    print(
        "Source heuristic:",
        heuristic(source),
    )

    print(
        "Target heuristic:",
        heuristic(target),
    )

    print("\nDIJKSTRA RESULT")

    print(json.dumps(
        dijkstra_result.to_dict(),
        indent=4,
    ))

    print("\nA* RESULT")

    print(json.dumps(
        astar_result.to_dict(),
        indent=4,
    ))

    print("\nCOMPARISON")

    print(
        "NetworkX reference:",
        reference_cost,
    )

    print(
        "Dijkstra cost:",
        dijkstra_result.total_combined_cost,
    )

    print(
        "A* cost:",
        astar_result.total_combined_cost,
    )

    print(
        "Dijkstra expanded nodes:",
        dijkstra_result.expanded_nodes,
    )

    print(
        "A* expanded nodes:",
        astar_result.expanded_nodes,
    )

    print(
        "Dijkstra runtime (ms):",
        dijkstra_result.runtime_ms,
    )

    print(
        "A* runtime (ms):",
        astar_result.runtime_ms,
    )

    assert dijkstra_result.found
    assert astar_result.found

    assert math.isclose(
        dijkstra_result.total_combined_cost,
        reference_cost,
        rel_tol=1e-9,
    )

    assert math.isclose(
        astar_result.total_combined_cost,
        reference_cost,
        rel_tol=1e-9,
    )

    assert heuristic(target) == 0.0

    print("\nA* demonstration: PASSED")


if __name__ == "__main__":
    main()