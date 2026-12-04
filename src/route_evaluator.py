import math
from dataclasses import dataclass

import networkx as nx


@dataclass(frozen=True)
class RouteEvaluation:

    valid: bool
    feasible: bool
    total_distance_m: float | None
    total_combined_cost: float | None
    number_of_edges: int
    message: str


def invalid_result(message, edge_count=0):

    return RouteEvaluation(
        valid=False,
        feasible=False,
        total_distance_m=None,
        total_combined_cost=None,
        number_of_edges=edge_count,
        message=message,
    )


def evaluate_route(
    graph,
    source,
    target,
    edge_path,
):

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError(
            "Expected MultiDiGraph."
        )

    if source not in graph or target not in graph:
        return invalid_result(
            "Unknown source or target."
        )

    edges = tuple(edge_path)

    if not edges:

        if source == target:

            return RouteEvaluation(
                valid=True,
                feasible=True,
                total_distance_m=0.0,
                total_combined_cost=0.0,
                number_of_edges=0,
                message="Valid zero-edge path.",
            )

        return invalid_result(
            "Empty path."
        )

    current = source

    visited = {source}

    distances = []
    costs = []

    feasible = True

    for edge in edges:

        if not isinstance(edge, (tuple, list)):
            return invalid_result(
                "Invalid edge identifier.",
                len(edges),
            )

        if len(edge) != 3:
            return invalid_result(
                "Expected (u, v, key).",
                len(edges),
            )

        u, v, key = edge

        if u != current:
            return invalid_result(
                "Disconnected path.",
                len(edges),
            )

        if not graph.has_edge(u, v, key):
            return invalid_result(
                "Edge does not exist.",
                len(edges),
            )

        if v in visited:
            return invalid_result(
                "Path contains a cycle.",
                len(edges),
            )

        data = graph[u][v][key]

        length = float(data["length"])
        cost = float(data["combined_cost"])

        if not math.isfinite(length) or length <= 0:
            raise ValueError(
                "Invalid edge length."
            )

        if not math.isfinite(cost) or cost < 0:
            raise ValueError(
                "Invalid edge cost."
            )

        if type(data["feasible"]) is not bool:
            raise ValueError(
                "Invalid feasibility attribute."
            )

        if data["feasible"] is False:
            feasible = False

        distances.append(length)
        costs.append(cost)

        visited.add(v)
        current = v

    if current != target:
        return invalid_result(
            "Incorrect target.",
            len(edges),
        )

    return RouteEvaluation(
        valid=True,
        feasible=feasible,
        total_distance_m=math.fsum(distances),
        total_combined_cost=math.fsum(costs),
        number_of_edges=len(edges),
        message=(
            "Evaluation completed."
            if feasible
            else "Path violates graph constraints."
        ),
    )