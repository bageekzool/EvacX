import math

import networkx as nx
import pytest

from src.route_evaluator import (
    RouteEvaluation,
    evaluate_route,
)


@pytest.fixture
def graph():

    graph = nx.MultiDiGraph()

    edges = [
        ("A", "B", 100.0, 0.4),
        ("B", "C", 150.0, 0.6),
        ("A", "C", 300.0, 1.2),
        ("B", "A", 100.0, 0.4),
    ]

    for u, v, length, cost in edges:

        graph.add_edge(
            u,
            v,
            length=length,
            combined_cost=cost,
            feasible=True,
        )

    return graph


@pytest.fixture
def path():

    return [
        ("A", "B", 0),
        ("B", "C", 0),
    ]


def test_result_type(graph, path):

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert isinstance(result, RouteEvaluation)


def test_valid_path(graph, path):

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert result.valid
    assert result.feasible
    assert result.number_of_edges == 2


def test_distance(graph, path):

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert result.total_distance_m == (
        pytest.approx(250.0)
    )


def test_objective(graph, path):

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert result.total_combined_cost == (
        pytest.approx(1.0)
    )


@pytest.mark.parametrize(
    "first_cost, second_cost, expected",
    [
        (0.4, 0.6, 1.0),
        (0.8, 0.6, 1.4),
        (1.0, 1.5, 2.5),
        (0.0, 0.0, 0.0),
    ],
)
def test_changed_costs(
    graph,
    path,
    first_cost,
    second_cost,
    expected,
):

    graph["A"]["B"][0]["combined_cost"] = (
        first_cost
    )

    graph["B"]["C"][0]["combined_cost"] = (
        second_cost
    )

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert result.total_combined_cost == (
        pytest.approx(expected)
    )


def test_infeasible_path(graph, path):

    graph["A"]["B"][0]["feasible"] = False

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert result.valid
    assert not result.feasible


def test_empty_path(graph):

    result = evaluate_route(
        graph, "A", "C", []
    )

    assert not result.valid
    assert not result.feasible
    assert result.total_combined_cost is None


def test_same_source_target(graph):

    result = evaluate_route(
        graph, "A", "A", []
    )

    assert result.valid
    assert result.feasible
    assert result.total_distance_m == 0
    assert result.total_combined_cost == 0


@pytest.mark.parametrize(
    "source, target",
    [
        ("X", "C"),
        ("A", "X"),
        ("X", "Y"),
    ],
)
def test_unknown_nodes(
    graph,
    path,
    source,
    target,
):

    result = evaluate_route(
        graph, source, target, path
    )

    assert not result.valid


def test_missing_edge(graph, path):

    graph.remove_edge("A", "B", 0)

    result = evaluate_route(
        graph, "A", "C", path
    )

    assert not result.valid


def test_invalid_edge_key(graph):

    result = evaluate_route(
        graph,
        "A",
        "C",
        [
            ("A", "B", 99),
            ("B", "C", 0),
        ],
    )

    assert not result.valid


def test_disconnected_path(graph):

    result = evaluate_route(
        graph,
        "A",
        "C",
        [
            ("A", "B", 0),
            ("A", "C", 0),
        ],
    )

    assert not result.valid


def test_wrong_target(graph):

    result = evaluate_route(
        graph,
        "A",
        "C",
        [("A", "B", 0)],
    )

    assert not result.valid


def test_cycle(graph):

    result = evaluate_route(
        graph,
        "A",
        "C",
        [
            ("A", "B", 0),
            ("B", "A", 0),
            ("A", "C", 0),
        ],
    )

    assert not result.valid


def test_parallel_edges(graph):

    graph.add_edge(
        "A",
        "B",
        length=120.0,
        combined_cost=0.9,
        feasible=True,
    )

    result = evaluate_route(
        graph,
        "A",
        "C",
        [
            ("A", "B", 1),
            ("B", "C", 0),
        ],
    )

    assert result.valid

    assert result.total_combined_cost == (
        pytest.approx(1.5)
    )

    assert result.total_distance_m == (
        pytest.approx(270.0)
    )


@pytest.mark.parametrize(
    "cost",
    [
        -1.0,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_cost(graph, path, cost):

    graph["A"]["B"][0]["combined_cost"] = cost

    with pytest.raises(ValueError):

        evaluate_route(
            graph, "A", "C", path
        )


@pytest.mark.parametrize(
    "length",
    [
        0,
        -1,
        math.nan,
        math.inf,
    ],
)
def test_invalid_length(graph, path, length):

    graph["A"]["B"][0]["length"] = length

    with pytest.raises(ValueError):

        evaluate_route(
            graph, "A", "C", path
        )


def test_invalid_feasibility(graph, path):

    graph["A"]["B"][0]["feasible"] = "True"

    with pytest.raises(ValueError):

        evaluate_route(
            graph, "A", "C", path
        )


def test_invalid_graph(path):

    with pytest.raises(TypeError):

        evaluate_route(
            nx.Graph(), "A", "C", path
        )


@pytest.mark.parametrize(
    "edge",
    [
        ("A", "B"),
        ("A", "B", 0, 1),
        "invalid",
    ],
)
def test_invalid_edge_structure(graph, edge):

    result = evaluate_route(
        graph, "A", "C", [edge]
    )

    assert not result.valid


def test_graph_unchanged(graph, path):

    original = graph.copy()

    evaluate_route(
        graph, "A", "C", path
    )

    assert nx.utils.graphs_equal(
        graph, original
    )


def test_reproducibility(graph, path):

    first = evaluate_route(
        graph, "A", "C", path
    )

    second = evaluate_route(
        graph, "A", "C", path
    )

    assert first == second