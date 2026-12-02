import heapq
import math

from itertools import count
from time import perf_counter

from src.heuristics import (
    create_admissible_heuristic,
)

from src.heuristic_cache import (
    GeographicCache,
)

from src.dijkstra import (
    build_route_result,
)

from src.route_result import (
    create_failed_result,
)


def astar_search(
    graph,
    source,
    target,
    geographic_cache=None,
):

    start_time = perf_counter()

    # Validate graph structure.
    if not graph.is_directed():
        raise TypeError(
            "Expected a directed graph."
        )

    if not graph.is_multigraph():
        raise TypeError(
            "Expected a multigraph."
        )

    # Validate source and target.
    if source not in graph:
        raise ValueError(
            "Source node does not exist."
        )

    if target not in graph:
        raise ValueError(
            "Target node does not exist."
        )

    # Validate usable edge costs.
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
                "A* requires finite "
                "nonnegative edge weights."
            )

    # Select heuristic implementation.
    if geographic_cache is None:

        heuristic, factor = (
            create_admissible_heuristic(
                graph,
                target,
            )
        )

        algorithm_name = "A*"

    else:

        if not isinstance(
            geographic_cache,
            GeographicCache,
        ):

            raise TypeError(
                "Invalid GeographicCache instance."
            )

        heuristic, factor = (
            geographic_cache.create_heuristic(
                graph,
                target,
            )
        )

        algorithm_name = "A* Cached"

    # Initialize search structures.
    distances = {
        source: 0.0
    }

    predecessors = {}

    queue = []

    tie_breaker = count()

    heapq.heappush(
        queue,
        (
            heuristic(source),
            next(tie_breaker),
            0.0,
            source,
        ),
    )

    expanded_nodes = 0
    relaxed_edges = 0

    # Main A* search loop.
    while queue:

        _, _, current_cost, current = (
            heapq.heappop(queue)
        )

        # Skip outdated entries.
        if current_cost > distances.get(
            current,
            math.inf,
        ):
            continue

        expanded_nodes += 1

        # Target reached.
        if current == target:

            result = build_route_result(
                graph=graph,
                source=source,
                target=target,
                predecessors=predecessors,
                expanded_nodes=expanded_nodes,
                relaxed_edges=relaxed_edges,
                start_time=start_time,
            )

            result.algorithm = algorithm_name

            return result

        # Examine outgoing directed edges.
        for _, neighbor, key, data in (
            graph.out_edges(
                current,
                keys=True,
                data=True,
            )
        ):

            # Enforce feasibility constraints.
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

            # Relax edge.
            if new_cost < old_cost:

                distances[neighbor] = new_cost

                predecessors[neighbor] = (
                    current,
                    key,
                )

                priority = (
                    new_cost
                    + heuristic(neighbor)
                )

                heapq.heappush(
                    queue,
                    (
                        priority,
                        next(tie_breaker),
                        new_cost,
                        neighbor,
                    ),
                )

    # No feasible route found.
    runtime_ms = (
        perf_counter() - start_time
    ) * 1000

    return create_failed_result(
        algorithm=algorithm_name,
        source=source,
        target=target,
        expanded_nodes=expanded_nodes,
        relaxed_edges=relaxed_edges,
        runtime_ms=runtime_ms,
    )