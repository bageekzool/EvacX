import math

import networkx as nx
import pytest

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.risk_assignment import (
    apply_risk_snapshot,
    summarize_risk_snapshot,
)

from src.dijkstra import dijkstra_search
from src.astar import astar_search


@pytest.fixture
def config():
    return OptimizationConfig()


@pytest.fixture
def graph(config):

    graph = nx.MultiDiGraph()

    edges = [
        ("S", "A", 100.0),
        ("A", "Q", 100.0),
        ("S", "B", 100.0),
        ("B", "C", 100.0),
        ("C", "Q", 100.0),
    ]

    for u, v, length in edges:

        graph.add_edge(
            u,
            v,
            length=length,
        )

    return enrich_graph(
        graph, config
    )


def test_empty_snapshot(graph, config):

    updated = apply_risk_snapshot(
        graph, config
    )

    assert nx.utils.graphs_equal(
        graph, updated
    )


def test_original_not_modified(graph, config):

    original = graph.copy()

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.5,
        },
    )

    assert updated is not graph

    assert nx.utils.graphs_equal(
        graph, original
    )

    assert graph["S"]["A"][0]["risk"] == 0


def test_topology_preserved(graph, config):

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.9,
        },
    )

    assert set(updated.nodes()) == (
        set(graph.nodes())
    )

    assert set(updated.edges(keys=True)) == (
        set(graph.edges(keys=True))
    )


def test_updated_costs(graph, config):

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.6,
        },
    )

    data = updated["S"]["A"][0]

    assert data["length"] == 100.0

    assert data["risk"] == (
        pytest.approx(0.6)
    )

    assert data["distance_cost"] == (
        pytest.approx(1.0)
    )

    assert data["risk_cost"] == (
        pytest.approx(0.6)
    )

    assert data["combined_cost"] == (
        pytest.approx(0.76)
    )


@pytest.mark.parametrize(
    "risk, expected",
    [
        (0.0, True),
        (0.5, True),
        (0.8, True),
        (0.81, False),
        (1.0, False),
    ],
)
def test_risk_constraint(
    graph, config, risk, expected
):

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): risk,
        },
    )

    assert (
        updated["S"]["A"][0]["feasible"]
        is expected
    )


def test_explicit_closure(graph, config):

    updated = apply_risk_snapshot(
        graph,
        config,
        closed_edges={
            ("S", "A", 0),
        },
    )

    data = updated["S"]["A"][0]

    assert data["is_open"] is False

    assert data["feasible"] is False

    assert data["risk"] == 0.0


def test_preserve_baseline_closure(
    graph, config
):

    graph["S"]["A"][0]["is_open"] = False

    graph["S"]["A"][0]["feasible"] = False

    updated = apply_risk_snapshot(
        graph, config
    )

    assert (
        updated["S"]["A"][0]["is_open"]
        is False
    )

    assert (
        updated["S"]["A"][0]["feasible"]
        is False
    )


def test_independent_snapshots(graph, config):

    first = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.9,
        },
        closed_edges={
            ("A", "Q", 0),
        },
    )

    second = apply_risk_snapshot(
        graph, config
    )

    assert (
        first["S"]["A"][0]["feasible"]
        is False
    )

    assert (
        second["S"]["A"][0]["feasible"]
        is True
    )

    assert (
        second["A"]["Q"][0]["is_open"]
        is True
    )

    assert second["S"]["A"][0]["risk"] == 0


@pytest.mark.parametrize(
    "risk",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
    ],
)
def test_invalid_risk(graph, config, risk):

    with pytest.raises(ValueError):

        apply_risk_snapshot(
            graph,
            config,
            edge_risks={
                ("S", "A", 0): risk,
            },
        )


def test_unknown_risk_edge(graph, config):

    with pytest.raises(ValueError):

        apply_risk_snapshot(
            graph,
            config,
            edge_risks={
                ("X", "Y", 0): 0.5,
            },
        )


def test_unknown_closed_edge(graph, config):

    with pytest.raises(ValueError):

        apply_risk_snapshot(
            graph,
            config,
            closed_edges={
                ("X", "Y", 0),
            },
        )


def test_parallel_edges(config):

    graph = nx.MultiDiGraph()

    graph.add_edge(
        "A", "B", length=100.0
    )

    graph.add_edge(
        "A", "B", length=150.0
    )

    graph = enrich_graph(
        graph, config
    )

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("A", "B", 0): 0.9,
            ("A", "B", 1): 0.2,
        },
    )

    assert updated["A"]["B"][0]["risk"] == 0.9

    assert updated["A"]["B"][1]["risk"] == 0.2

    assert (
        updated["A"]["B"][0]["feasible"]
        is False
    )

    assert (
        updated["A"]["B"][1]["feasible"]
        is True
    )


def test_summary(graph, config):

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.9,
            ("A", "Q", 0): 0.5,
        },
        closed_edges={
            ("S", "B", 0),
        },
    )

    summary = summarize_risk_snapshot(
        updated
    )

    assert summary["total_edges"] == 5

    assert summary["affected_edges"] == 2

    assert summary["unaffected_edges"] == 3

    assert summary["closed_edges"] == 1

    assert summary["feasible_edges"] == 3

    assert summary["infeasible_edges"] == 2

    assert summary["affected_percent"] == 40

    assert summary["maximum_risk"] == 0.9

    assert summary["mean_risk"] == (
        pytest.approx(0.28)
    )


def test_empty_graph(config):

    graph = nx.MultiDiGraph()

    updated = apply_risk_snapshot(
        graph, config
    )

    summary = summarize_risk_snapshot(
        updated
    )

    assert summary["total_edges"] == 0

    assert summary["mean_risk"] == 0

    assert summary["affected_percent"] == 0


def test_invalid_graph_type(config):

    graph = nx.Graph()

    with pytest.raises(TypeError):

        apply_risk_snapshot(
            graph, config
        )


def test_invalid_availability(graph, config):

    graph["S"]["A"][0]["is_open"] = "False"

    with pytest.raises(ValueError):

        apply_risk_snapshot(
            graph, config
        )


@pytest.mark.parametrize(
    "search",
    [
        dijkstra_search,
        astar_search,
    ],
)
def test_optimizer_integration(
    graph, config, search
):

    baseline = search(
        graph, "S", "Q"
    )

    assert baseline.found

    assert baseline.node_path == [
        "S", "A", "Q"
    ]

    updated = apply_risk_snapshot(
        graph,
        config,
        edge_risks={
            ("S", "A", 0): 0.7,
            ("A", "Q", 0): 0.7,
            ("S", "B", 0): 0.1,
            ("B", "C", 0): 0.1,
            ("C", "Q", 0): 0.1,
        },
    )

    result = search(
        updated, "S", "Q"
    )

    assert result.found

    assert result.node_path == [
        "S", "B", "C", "Q"
    ]

    assert result.total_combined_cost == (
        pytest.approx(1.38)
    )