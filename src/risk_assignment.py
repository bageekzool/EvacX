import networkx as nx

from src.optimization_model import (
    normalize_distance,
    normalize_risk,
    calculate_edge_cost,
    is_edge_feasible,
    validate_risk,
)


def apply_risk_snapshot(
    graph,
    config,
    edge_risks=None,
    closed_edges=None,
):

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError(
            "Expected a directed multigraph."
        )

    if edge_risks is None:
        edge_risks = {}

    if closed_edges is None:
        closed_edges = set()

    edge_risks = dict(edge_risks)
    closed_edges = set(closed_edges)

    known_edges = set(
        graph.edges(keys=True)
    )

    # Validate edge identifiers before updating.
    for edge in edge_risks:

        if edge not in known_edges:
            raise ValueError(
                f"Unknown risk edge: {edge}"
            )

    for edge in closed_edges:

        if edge not in known_edges:
            raise ValueError(
                f"Unknown closed edge: {edge}"
            )

    # Validate all supplied risk values.
    validated_risks = {
        edge: validate_risk(risk)
        for edge, risk in edge_risks.items()
    }

    # Preserve the input graph.
    updated_graph = graph.copy()

    for u, v, key, data in updated_graph.edges(
        keys=True,
        data=True,
    ):

        edge = (u, v, key)

        length = float(data["length"])

        # Unspecified risks are zero in each snapshot.
        risk = validated_risks.get(
            edge, 0.0
        )

        baseline_is_open = data.get(
            "is_open", True
        )

        if not isinstance(
            baseline_is_open, bool
        ):
            raise ValueError(
                f"Invalid availability: {edge}"
            )

        is_open = (
            baseline_is_open
            and edge not in closed_edges
        )

        data["risk"] = risk

        data["is_open"] = is_open

        data["distance_cost"] = (
            normalize_distance(
                length, config
            )
        )

        data["risk_cost"] = normalize_risk(
            length,
            risk,
            config,
        )

        data["combined_cost"] = (
            calculate_edge_cost(
                length,
                risk,
                config,
            )
        )

        data["feasible"] = is_edge_feasible(
            risk,
            is_open,
            config,
        )

    return updated_graph


def summarize_risk_snapshot(graph):

    edges = [
        data
        for _, _, _, data in graph.edges(
            keys=True,
            data=True,
        )
    ]

    count = len(edges)

    affected_edges = sum(
        data["risk"] > 0
        for data in edges
    )

    closed_edges = sum(
        data["is_open"] is False
        for data in edges
    )

    feasible_edges = sum(
        data["feasible"] is True
        for data in edges
    )

    risks = [
        float(data["risk"])
        for data in edges
    ]

    costs = [
        float(data["combined_cost"])
        for data in edges
    ]

    return {
        "nodes": graph.number_of_nodes(),

        "total_edges": count,

        "affected_edges": affected_edges,

        "unaffected_edges":
            count - affected_edges,

        "closed_edges": closed_edges,

        "feasible_edges": feasible_edges,

        "infeasible_edges":
            count - feasible_edges,

        "affected_percent":
            100 * affected_edges / count
            if count else 0.0,

        "minimum_risk":
            min(risks, default=0.0),

        "maximum_risk":
            max(risks, default=0.0),

        "mean_risk":
            sum(risks) / count
            if count else 0.0,

        "total_network_cost":
            sum(costs),
    }