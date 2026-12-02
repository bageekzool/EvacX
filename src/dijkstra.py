import heapq
import math

from itertools import count
from time import perf_counter

from src.route_result import (
    RouteResult,
    create_failed_result,
)


def build_route_result(
    graph,
    source,
    target,
    predecessors,
    expanded_nodes,
    relaxed_edges,
    start_time,
):

    node_path = [target]
    edge_path = []

    current = target

    while current != source:

        previous, key = predecessors[current]

        edge_path.append(
            (previous, current, key)
        )

        node_path.append(previous)

        current = previous

    node_path.reverse()
    edge_path.reverse()

    total_distance = 0.0
    total_distance_cost = 0.0
    total_risk_cost = 0.0
    total_combined_cost = 0.0
    maximum_risk = 0.0

    for u, v, key in edge_path:

        data = graph[u][v][key]

        total_distance += float(
            data["length"]
        )

        total_distance_cost += float(
            data["distance_cost"]
        )

        total_risk_cost += float(
            data["risk_cost"]
        )

        total_combined_cost += float(
            data["combined_cost"]
        )

        maximum_risk = max(
            maximum_risk,
            float(data["risk"]),
        )

    runtime_ms = (
        perf_counter() - start_time
    ) * 1000

    return RouteResult(
        algorithm="Dijkstra",

        source=source,
        target=target,

        found=True,

        node_path=node_path,
        edge_path=edge_path,

        total_distance_m=total_distance,

        total_distance_cost=total_distance_cost,
        total_risk_cost=total_risk_cost,
        total_combined_cost=total_combined_cost,

        maximum_risk=maximum_risk,

        expanded_nodes=expanded_nodes,
        relaxed_edges=relaxed_edges,

        runtime_ms=runtime_ms,

        message="Optimal route found.",
    )


def dijkstra_search(
    graph,
    source,
    target,
):

    start_time = perf_counter()

    if source not in graph:

        raise ValueError(
            "Source node does not exist."
        )

    if target not in graph:

        raise ValueError(
            "Target node does not exist."
        )

    if not graph.is_directed():

        raise TypeError(
            "Expected a directed graph."
        )

    if not graph.is_multigraph():

        raise TypeError(
            "Expected a multigraph."
        )

    # Validate all usable edge weights.
    for _, _, _, data in graph.edges(
        keys=True,
        data=True,
    ):

        if data["feasible"] is not True:
            continue

        weight = float(
            data["combined_cost"]
        )

        if not math.isfinite(weight) or weight < 0:

            raise ValueError(
                "Dijkstra requires finite "
                "nonnegative edge weights."
            )

    distances = {
        source: 0.0
    }

    predecessors = {}

    visited = set()

    queue = []

    tie_breaker = count()

    heapq.heappush(
        queue,
        (
            0.0,
            next(tie_breaker),
            source,
        ),
    )

    expanded_nodes = 0
    relaxed_edges = 0

    while queue:

        current_cost, _, current = (
            heapq.heappop(queue)
        )

        if current in visited:
            continue

        if current_cost > distances.get(
            current,
            math.inf,
        ):
            continue

        visited.add(current)

        expanded_nodes += 1

        if current == target:

            return build_route_result(
                graph=graph,
                source=source,
                target=target,
                predecessors=predecessors,
                expanded_nodes=expanded_nodes,
                relaxed_edges=relaxed_edges,
                start_time=start_time,
            )

        for _, neighbor, key, data in (
            graph.out_edges(
                current,
                keys=True,
                data=True,
            )
        ):

            if data["feasible"] is not True:
                continue

            relaxed_edges += 1

            edge_cost = float(
                data["combined_cost"]
            )

            new_cost = (
                current_cost + edge_cost
            )

            old_cost = distances.get(
                neighbor,
                math.inf,
            )

            if new_cost < old_cost:

                distances[neighbor] = new_cost

                predecessors[neighbor] = (
                    current,
                    key,
                )

                heapq.heappush(
                    queue,
                    (
                        new_cost,
                        next(tie_breaker),
                        neighbor,
                    ),
                )

    runtime_ms = (
        perf_counter() - start_time
    ) * 1000

    return create_failed_result(
        algorithm="Dijkstra",
        source=source,
        target=target,
        expanded_nodes=expanded_nodes,
        relaxed_edges=relaxed_edges,
        runtime_ms=runtime_ms,
    )