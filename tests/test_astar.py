import math
import random

import networkx as nx
import pytest

from src.optimization_model import (
    OptimizationConfig,
    calculate_edge_cost,
    normalize_risk,
    is_edge_feasible,
)

from src.graph_costs import (
    enrich_graph,
    create_feasible_graph,
)

from src.heuristics import (
    haversine_distance,
    create_admissible_heuristic,
)

from src.dijkstra import dijkstra_search
from src.astar import astar_search


def make_graph(edges, config=None):

    if config is None:
        config = OptimizationConfig()

    graph = nx.MultiDiGraph()

    for u, v, length in edges:
        graph.add_edge(
            u, v,
            length=float(length),
        )

    return enrich_graph(graph, config)


def set_edge_state(
    graph, u, v, key,
    risk, is_open, config,
):

    data = graph[u][v][key]

    data["risk"] = risk
    data["is_open"] = is_open

    data["risk_cost"] = normalize_risk(
        data["length"], risk, config
    )

    data["combined_cost"] = calculate_edge_cost(
        data["length"], risk, config
    )

    data["feasible"] = is_edge_feasible(
        risk, is_open, config
    )


def make_geographic_graph(seed=42):

    rng = random.Random(seed)

    graph = nx.MultiDiGraph(
        crs="epsg:4326"
    )

    for node in range(15):

        graph.add_node(
            node,
            x=rng.uniform(0, 0.02),
            y=rng.uniform(0, 0.02),
        )

    for u in graph.nodes():

        for v in graph.nodes():

            if u == v:
                continue

            if rng.random() >= 0.25:
                continue

            distance = haversine_distance(
                graph.nodes[u]["y"],
                graph.nodes[u]["x"],
                graph.nodes[v]["y"],
                graph.nodes[v]["x"],
            )

            length = distance * rng.uniform(
                1.0, 2.0
            )

            graph.add_edge(
                u, v,
                length=length,
            )

            if rng.random() < 0.15:

                graph.add_edge(
                    u, v,
                    length=length * 1.2,
                )

    config = OptimizationConfig()

    graph = enrich_graph(graph, config)

    for u, v, key in graph.edges(keys=True):

        risk = rng.uniform(0, 1)
        is_open = rng.random() > 0.15

        set_edge_state(
            graph,
            u, v, key,
            risk, is_open,
            config,
        )

    return graph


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

    result = astar_search(graph, "S", "Q")

    assert result.found
    assert result.algorithm == "A*"

    assert result.node_path == [
        "S", "B", "A", "C", "Q"
    ]

    assert result.total_distance_m == 700

    assert result.total_combined_cost == (
        pytest.approx(2.8)
    )


def test_parallel_edges():

    graph = make_graph([
        ("A", "B", 300),
        ("A", "B", 100),
    ])

    result = astar_search(graph, "A", "B")

    assert result.found

    assert result.edge_path == [
        ("A", "B", 1)
    ]


def test_blocked_parallel_edge():

    config = OptimizationConfig()

    graph = make_graph([
        ("A", "B", 100),
        ("A", "B", 300),
    ], config)

    set_edge_state(
        graph, "A", "B", 0,
        0.0, False, config
    )

    result = astar_search(graph, "A", "B")

    assert result.found

    assert result.edge_path == [
        ("A", "B", 1)
    ]


def test_risk_aware_route_selection():

    config = OptimizationConfig()

    graph = make_graph([
        ("S", "A", 100),
        ("A", "Q", 100),
        ("S", "B", 100),
        ("B", "C", 100),
        ("C", "Q", 100),
    ], config)

    for u, v in [
        ("S", "A"),
        ("A", "Q"),
    ]:

        set_edge_state(
            graph, u, v, 0,
            0.7, True, config
        )

    for u, v in [
        ("S", "B"),
        ("B", "C"),
        ("C", "Q"),
    ]:

        set_edge_state(
            graph, u, v, 0,
            0.1, True, config
        )

    result = astar_search(graph, "S", "Q")

    assert result.found

    assert result.node_path == [
        "S", "B", "C", "Q"
    ]

    assert result.total_distance_m == 300

    assert result.total_combined_cost == (
        pytest.approx(1.38)
    )


def test_high_risk_edge_excluded():

    config = OptimizationConfig()

    graph = make_graph([
        ("S", "Q", 50),
        ("S", "A", 100),
        ("A", "Q", 100),
    ], config)

    set_edge_state(
        graph, "S", "Q", 0,
        0.9, True, config
    )

    result = astar_search(graph, "S", "Q")

    assert result.found

    assert result.node_path == [
        "S", "A", "Q"
    ]


def test_no_route():

    graph = make_graph([
        ("A", "B", 100),
    ])

    graph.add_node("C")

    result = astar_search(graph, "A", "C")

    assert not result.found
    assert result.node_path == []
    assert result.total_combined_cost is None


def test_directed_edges():

    graph = make_graph([
        ("A", "B", 100),
    ])

    assert astar_search(
        graph, "A", "B"
    ).found

    assert not astar_search(
        graph, "B", "A"
    ).found


def test_all_edges_blocked():

    config = OptimizationConfig()

    graph = make_graph([
        ("A", "B", 100),
    ], config)

    set_edge_state(
        graph, "A", "B", 0,
        0.0, False, config
    )

    result = astar_search(graph, "A", "B")

    assert not result.found


def test_source_equals_target():

    graph = make_graph([
        ("A", "B", 100),
    ])

    result = astar_search(graph, "A", "A")

    assert result.found
    assert result.node_path == ["A"]
    assert result.edge_path == []
    assert result.total_combined_cost == 0


def test_zero_cost_cycle():

    config = OptimizationConfig(
        distance_weight=0,
        risk_weight=1,
    )

    graph = make_graph([
        ("A", "B", 100),
        ("B", "A", 100),
        ("B", "C", 100),
    ], config)

    result = astar_search(graph, "A", "C")

    assert result.found
    assert result.total_combined_cost == 0
    assert result.node_path == ["A", "B", "C"]


@pytest.mark.parametrize(
    "source,target",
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
        astar_search(graph, source, target)


@pytest.mark.parametrize(
    "cost",
    [-1.0, math.nan, math.inf],
)
def test_invalid_cost(cost):

    graph = make_graph([
        ("A", "B", 100),
    ])

    graph["A"]["B"][0]["combined_cost"] = cost

    with pytest.raises(ValueError):
        astar_search(graph, "A", "B")


def test_haversine_zero_distance():

    assert haversine_distance(
        39.0, 34.0,
        39.0, 34.0,
    ) == 0


def test_haversine_symmetry():

    forward = haversine_distance(
        39.0, 34.0,
        39.01, 34.01,
    )

    backward = haversine_distance(
        39.01, 34.01,
        39.0, 34.0,
    )

    assert forward > 0

    assert forward == pytest.approx(backward)


def test_heuristic_target_zero():

    graph = make_geographic_graph()

    heuristic, factor = (
        create_admissible_heuristic(graph, 14)
    )

    assert heuristic(14) == 0
    assert factor > 0


def test_heuristic_without_coordinates():

    graph = make_graph([
        ("A", "B", 100),
    ])

    heuristic, factor = (
        create_admissible_heuristic(
            graph, "B"
        )
    )

    assert factor == 0
    assert heuristic("A") == 0


def test_heuristic_zero_cost():

    graph = make_geographic_graph()

    for _, _, _, data in graph.edges(
        keys=True, data=True
    ):

        if data["feasible"]:
            data["combined_cost"] = 0.0

    heuristic, factor = (
        create_admissible_heuristic(graph, 14)
    )

    assert factor == 0

    for node in graph.nodes():
        assert heuristic(node) == 0


def test_heuristic_invalid_coordinates():

    graph = make_geographic_graph()

    graph.nodes[0]["y"] = math.nan

    heuristic, factor = (
        create_admissible_heuristic(graph, 14)
    )

    assert factor == 0
    assert heuristic(0) == 0


@pytest.mark.parametrize("seed", range(10))
def test_heuristic_admissibility(seed):

    graph = make_geographic_graph(seed)

    feasible = create_feasible_graph(graph)

    target = 14

    heuristic, _ = (
        create_admissible_heuristic(
            graph, target
        )
    )

    exact_costs = nx.single_source_dijkstra_path_length(
        feasible.reverse(copy=False),
        target,
        weight="combined_cost",
    )

    for node, exact in exact_costs.items():

        assert heuristic(node) <= exact + 1e-9


@pytest.mark.parametrize("seed", range(10))
def test_heuristic_consistency(seed):

    graph = make_geographic_graph(seed)

    heuristic, _ = (
        create_admissible_heuristic(
            graph, 14
        )
    )

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):

        if not data["feasible"]:
            continue

        assert heuristic(u) <= (
            data["combined_cost"]
            + heuristic(v)
            + 1e-9
        )


def test_flow_conservation():

    graph = make_geographic_graph()

    feasible = create_feasible_graph(graph)

    source, target = next(
        (u, v)
        for u, v in feasible.edges()
        if u != v
    )

    result = astar_search(
        graph, source, target
    )

    assert result.found

    balance = dict.fromkeys(graph.nodes(), 0)

    for u, v, key in result.edge_path:

        assert graph.has_edge(u, v, key)
        assert graph[u][v][key]["feasible"]

        balance[u] += 1
        balance[v] -= 1

    for node, value in balance.items():

        expected = (
            1 if node == source
            else -1 if node == target
            else 0
        )

        assert value == expected


def test_graph_not_modified():

    graph = make_geographic_graph()

    before = graph.copy()

    astar_search(graph, 0, 14)

    assert nx.utils.graphs_equal(
        graph, before
    )


@pytest.mark.parametrize("seed", range(30))
def test_random_graph_against_references(seed):

    graph = make_geographic_graph(seed)

    feasible = create_feasible_graph(graph)

    source = 0
    target = 14

    astar = astar_search(
        graph, source, target
    )

    dijkstra = dijkstra_search(
        graph, source, target
    )

    if not nx.has_path(
        feasible, source, target
    ):

        assert not astar.found
        assert not dijkstra.found
        return

    reference_cost = nx.dijkstra_path_length(
        feasible,
        source,
        target,
        weight="combined_cost",
    )

    assert astar.found
    assert dijkstra.found

    assert astar.total_combined_cost == (
        pytest.approx(reference_cost)
    )

    assert astar.total_combined_cost == (
        pytest.approx(
            dijkstra.total_combined_cost
        )
    )

    assert len(set(astar.node_path)) == (
        len(astar.node_path)
    )

    assert len(astar.edge_path) == (
        len(astar.node_path) - 1
    )

    for i, (u, v, key) in enumerate(
        astar.edge_path
    ):

        assert astar.node_path[i] == u
        assert astar.node_path[i + 1] == v
        assert graph[u][v][key]["feasible"]

    expected_cost = sum(
        graph[u][v][key]["combined_cost"]
        for u, v, key in astar.edge_path
    )

    assert astar.total_combined_cost == (
        pytest.approx(expected_cost)
    )