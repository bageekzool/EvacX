import math
import random

import networkx as nx
import pytest

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import (
    enrich_graph,
    create_feasible_graph,
)

from src.dijkstra import dijkstra_search


def make_graph(edges, risk=0.0):

    graph = nx.MultiDiGraph()

    for u, v, length in edges:

        graph.add_edge(
            u,
            v,
            length=float(length),
        )

    config = OptimizationConfig(
        distance_weight=1.0,
        risk_weight=0.0,
    )

    return enrich_graph(
        graph,
        config,
        default_risk=risk,
    )


def test_known_optimal_route():

    graph = make_graph([
        ("S", "A", 400),
        ("S", "B", 200),
        ("B", "A", 100),
        ("A", "C", 300),
        ("B", "C", 500),
        ("B", "Q", 800),
        ("C", "Q", 100),
    ])

    result = dijkstra_search(
        graph, "S", "Q"
    )

    assert result.found

    assert result.node_path == [
        "S", "B", "A", "C", "Q"
    ]

    assert result.total_distance_m == (
        pytest.approx(700.0)
    )

    assert result.total_combined_cost == (
        pytest.approx(7.0)
    )


def test_parallel_edges():

    graph = make_graph([
        ("A", "B", 300),
        ("A", "B", 100),
    ])

    result = dijkstra_search(
        graph, "A", "B"
    )

    assert result.found

    assert result.edge_path == [
        ("A", "B", 1)
    ]

    assert result.total_combined_cost == (
        pytest.approx(1.0)
    )


def test_blocked_parallel_edge():

    graph = make_graph([
        ("A", "B", 100),
        ("A", "B", 300),
    ])

    graph["A"]["B"][0]["is_open"] = False
    graph["A"]["B"][0]["feasible"] = False

    result = dijkstra_search(
        graph, "A", "B"
    )

    assert result.found

    assert result.edge_path == [
        ("A", "B", 1)
    ]

    assert result.total_combined_cost == (
        pytest.approx(3.0)
    )


def test_blocked_shortest_route():

    graph = make_graph([
        ("S", "Q", 50),
        ("S", "A", 100),
        ("A", "Q", 100),
    ])

    graph["S"]["Q"][0]["is_open"] = False
    graph["S"]["Q"][0]["feasible"] = False

    result = dijkstra_search(
        graph, "S", "Q"
    )

    assert result.found

    assert result.node_path == [
        "S", "A", "Q"
    ]

    assert result.total_combined_cost == (
        pytest.approx(2.0)
    )


def test_high_risk_route_excluded():

    graph = nx.MultiDiGraph()

    graph.add_edge("S", "Q", length=50.0)
    graph.add_edge("S", "A", length=100.0)
    graph.add_edge("A", "Q", length=100.0)

    config = OptimizationConfig()

    graph = enrich_graph(graph, config)

    from src.optimization_model import (
        calculate_edge_cost,
        normalize_risk,
        is_edge_feasible,
    )

    data = graph["S"]["Q"][0]

    data["risk"] = 0.9

    data["risk_cost"] = normalize_risk(
        50.0, 0.9, config
    )

    data["combined_cost"] = (
        calculate_edge_cost(
            50.0, 0.9, config
        )
    )

    data["feasible"] = is_edge_feasible(
        0.9, True, config
    )

    result = dijkstra_search(
        graph, "S", "Q"
    )

    assert result.found

    assert result.node_path == [
        "S", "A", "Q"
    ]

    assert result.total_combined_cost == (
        pytest.approx(0.8)
    )


def test_no_route():

    graph = make_graph([
        ("A", "B", 100),
    ])

    graph.add_node("C")

    result = dijkstra_search(
        graph, "A", "C"
    )

    assert result.found is False
    assert result.node_path == []
    assert result.edge_path == []

    assert result.total_combined_cost is None


def test_all_edges_blocked():

    graph = make_graph([
        ("A", "B", 100),
    ])

    graph["A"]["B"][0]["is_open"] = False
    graph["A"]["B"][0]["feasible"] = False

    result = dijkstra_search(
        graph, "A", "B"
    )

    assert not result.found


def test_directed_edge():

    graph = make_graph([
        ("A", "B", 100),
    ])

    forward = dijkstra_search(
        graph, "A", "B"
    )

    reverse = dijkstra_search(
        graph, "B", "A"
    )

    assert forward.found
    assert not reverse.found


def test_source_equals_target():

    graph = make_graph([
        ("A", "B", 100),
    ])

    result = dijkstra_search(
        graph, "A", "A"
    )

    assert result.found
    assert result.node_path == ["A"]
    assert result.edge_path == []

    assert result.total_distance_m == 0.0
    assert result.total_combined_cost == 0.0


def test_zero_cost_edges():

    graph = nx.MultiDiGraph()

    graph.add_edge("A", "B", length=100.0)
    graph.add_edge("B", "C", length=100.0)

    config = OptimizationConfig(
        distance_weight=0.0,
        risk_weight=1.0,
    )

    graph = enrich_graph(
        graph, config
    )

    result = dijkstra_search(
        graph, "A", "C"
    )

    assert result.found

    assert result.total_combined_cost == 0.0
    assert result.total_distance_m == 200.0


def test_zero_cost_cycle():

    graph = nx.MultiDiGraph()

    graph.add_edge("A", "B", length=100.0)
    graph.add_edge("B", "A", length=100.0)
    graph.add_edge("B", "C", length=100.0)

    config = OptimizationConfig(
        distance_weight=0.0,
        risk_weight=1.0,
    )

    graph = enrich_graph(
        graph, config
    )

    result = dijkstra_search(
        graph, "A", "C"
    )

    assert result.found

    assert result.node_path == [
        "A", "B", "C"
    ]

    assert len(set(result.node_path)) == (
        len(result.node_path)
    )


@pytest.mark.parametrize(
    "source, target",
    [
        ("X", "B"),
        ("A", "X"),
    ],
)
def test_missing_nodes(source, target):

    graph = make_graph([
        ("A", "B", 100),
    ])

    with pytest.raises(ValueError):

        dijkstra_search(
            graph, source, target
        )


@pytest.mark.parametrize(
    "weight",
    [-1.0, math.nan, math.inf],
)
def test_invalid_weights(weight):

    graph = make_graph([
        ("A", "B", 100),
    ])

    graph["A"]["B"][0][
        "combined_cost"
    ] = weight

    with pytest.raises(ValueError):

        dijkstra_search(
            graph, "A", "B"
        )


def test_route_cost_consistency():

    graph = make_graph([
        ("A", "B", 100),
        ("B", "C", 200),
        ("A", "C", 500),
    ])

    result = dijkstra_search(
        graph, "A", "C"
    )

    expected = sum(
        graph[u][v][key]["combined_cost"]
        for u, v, key in result.edge_path
    )

    assert result.total_combined_cost == (
        pytest.approx(expected)
    )

    assert result.number_of_nodes == (
        result.number_of_edges + 1
    )


def test_graph_not_modified():

    graph = make_graph([
        ("A", "B", 100),
        ("B", "C", 200),
    ])

    before = graph.copy()

    dijkstra_search(
        graph, "A", "C"
    )

    assert nx.utils.graphs_equal(
        graph, before
    )


def test_flow_conservation():

    graph = make_graph([
        ("S", "A", 100),
        ("A", "B", 200),
        ("B", "Q", 100),
    ])

    result = dijkstra_search(
        graph, "S", "Q"
    )

    assert result.found

    balance = {
        node: 0
        for node in graph.nodes()
    }

    for u, v, key in result.edge_path:

        assert graph.has_edge(u, v, key)
        assert graph[u][v][key]["feasible"]

        balance[u] += 1
        balance[v] -= 1

    for node, value in balance.items():

        if node == "S":
            assert value == 1

        elif node == "Q":
            assert value == -1

        else:
            assert value == 0


@pytest.mark.parametrize(
    "seed",
    range(30),
)
def test_random_graph_against_networkx(seed):

    rng = random.Random(seed)

    graph = nx.MultiDiGraph()

    graph.add_nodes_from(range(12))

    for u in range(12):

        for v in range(12):

            if u != v and rng.random() < 0.25:

                graph.add_edge(
                    u,
                    v,
                    length=float(
                        rng.randint(10, 500)
                    ),
                )

                if rng.random() < 0.15:

                    graph.add_edge(
                        u,
                        v,
                        length=float(
                            rng.randint(10, 500)
                        ),
                    )

    config = OptimizationConfig()

    graph = enrich_graph(
        graph, config
    )

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):

        if rng.random() < 0.15:

            data["is_open"] = False
            data["feasible"] = False

    reference_graph = (
        create_feasible_graph(graph)
    )

    source = 0
    target = 11

    result = dijkstra_search(
        graph,
        source,
        target,
    )

    if not nx.has_path(
        reference_graph,
        source,
        target,
    ):

        assert not result.found

    else:

        reference_cost = (
            nx.dijkstra_path_length(
                reference_graph,
                source,
                target,
                weight="combined_cost",
            )
        )

        assert result.found

        assert result.total_combined_cost == (
            pytest.approx(reference_cost)
        )

        for u, v, key in result.edge_path:

            assert graph[u][v][key]["feasible"]

        assert len(set(result.node_path)) == (
            len(result.node_path)
        )