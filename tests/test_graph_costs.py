import math
from pathlib import Path

import networkx as nx
import osmnx as ox
import pytest

from src.map_loader import load_config

from src.optimization_model import (
    OptimizationConfig,
    load_optimization_config,
)

from src.graph_costs import (
    enrich_graph,
    create_feasible_graph,
    create_edge_cost_table,
    summarize_graph,
    load_enriched_graph,
    parse_boolean,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def config():
    return OptimizationConfig()


@pytest.fixture
def sample_graph():

    graph = nx.MultiDiGraph(crs="epsg:4326")

    graph.add_node("A", x=34.16, y=39.14)
    graph.add_node("B", x=34.17, y=39.14)
    graph.add_node("C", x=34.18, y=39.14)

    graph.add_edge(
        "A", "B",
        key=0,
        length=100.0,
        oneway=True,
    )

    graph.add_edge(
        "A", "B",
        key=1,
        length=150.0,
        oneway=True,
    )

    graph.add_edge(
        "B", "C",
        key=0,
        length=200.0,
        oneway=True,
    )

    return graph


def test_original_graph_not_modified(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    assert enriched is not sample_graph

    for _, _, _, data in sample_graph.edges(
        keys=True,
        data=True,
    ):
        assert "combined_cost" not in data
        assert "risk" not in data


def test_graph_structure_preserved(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    assert set(enriched.nodes()) == set(
        sample_graph.nodes()
    )

    assert set(enriched.edges(keys=True)) == set(
        sample_graph.edges(keys=True)
    )

    assert enriched.is_directed()
    assert enriched.is_multigraph()


def test_all_required_attributes(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    required = {
        "length",
        "risk",
        "is_open",
        "distance_cost",
        "risk_cost",
        "combined_cost",
        "feasible",
    }

    for _, _, _, data in enriched.edges(
        keys=True,
        data=True,
    ):
        assert required.issubset(data)


def test_baseline_cost(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    for _, _, _, data in enriched.edges(
        keys=True,
        data=True,
    ):

        expected = 0.4 * data["length"] / 100

        assert data["risk"] == 0.0
        assert data["risk_cost"] == 0.0

        assert data["combined_cost"] == pytest.approx(
            expected
        )

        assert data["is_open"] is True
        assert data["feasible"] is True


def test_nonzero_risk_cost(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
        default_risk=0.5,
    )

    edge = enriched["A"]["B"][0]

    assert edge["distance_cost"] == pytest.approx(1.0)
    assert edge["risk_cost"] == pytest.approx(0.5)
    assert edge["combined_cost"] == pytest.approx(0.7)


def test_high_risk_edges_excluded(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
        default_risk=0.9,
    )

    feasible = create_feasible_graph(
        enriched
    )

    assert feasible.number_of_edges() == 0

    assert enriched.number_of_edges() == 3


def test_closed_edges_excluded(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
        default_is_open=False,
    )

    feasible = create_feasible_graph(
        enriched
    )

    assert feasible.number_of_edges() == 0
    assert feasible.number_of_nodes() == 3


def test_parallel_edge_preservation(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    enriched["A"]["B"][0]["is_open"] = False
    enriched["A"]["B"][0]["feasible"] = False

    feasible = create_feasible_graph(
        enriched
    )

    assert not feasible.has_edge("A", "B", 0)
    assert feasible.has_edge("A", "B", 1)

    assert enriched.has_edge("A", "B", 0)


def test_edge_cost_table(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    table = create_edge_cost_table(
        enriched
    )

    assert len(table) == 3

    assert not table.duplicated(
        subset=["u", "v", "key"]
    ).any()

    assert "combined_cost" in table.columns


def test_summary(
    sample_graph,
    config,
):

    enriched = enrich_graph(
        sample_graph,
        config,
    )

    report = summarize_graph(
        enriched,
        config,
    )

    assert report["nodes"] == 3
    assert report["edges"] == 3

    assert report["feasible_edges"] == 3
    assert report["invalid_cost_count"] == 0

    assert report["total_network_edge_cost"] == (
        pytest.approx(1.8)
    )

    assert report["integrity_passed"] is True


@pytest.mark.parametrize(
    "value, expected",
    [
        (True, True),
        (False, False),
        ("True", True),
        ("False", False),
        ("true", True),
        ("false", False),
    ],
)
def test_boolean_conversion(value, expected):

    assert parse_boolean(value) is expected


def test_invalid_boolean():

    with pytest.raises(ValueError):
        parse_boolean("unknown")


@pytest.fixture(scope="module")
def real_graphs():

    map_config = load_config()

    raw_path = (
        PROJECT_ROOT / map_config["graphml_path"]
    )

    enriched_path = (
        PROJECT_ROOT
        / "data"
        / "processed"
        / f'{map_config["map_id"]}_baseline.graphml'
    )

    assert raw_path.is_file()
    assert enriched_path.is_file()

    raw_graph = ox.io.load_graphml(
        filepath=raw_path
    )

    enriched_graph = load_enriched_graph(
        enriched_path
    )

    return raw_graph, enriched_graph


def test_real_graph_topology(real_graphs):

    raw, enriched = real_graphs

    assert set(raw.nodes()) == set(
        enriched.nodes()
    )

    assert set(raw.edges(keys=True)) == set(
        enriched.edges(keys=True)
    )


def test_real_graph_attribute_types(real_graphs):

    _, enriched = real_graphs

    numeric_attributes = [
        "risk",
        "distance_cost",
        "risk_cost",
        "combined_cost",
    ]

    for _, _, _, data in enriched.edges(
        keys=True,
        data=True,
    ):

        for attribute in numeric_attributes:

            assert isinstance(
                data[attribute],
                float,
            )

            assert math.isfinite(
                data[attribute]
            )

        assert isinstance(data["is_open"], bool)
        assert isinstance(data["feasible"], bool)


def test_real_graph_cost_consistency(real_graphs):

    raw, enriched = real_graphs

    config = load_optimization_config()

    for u, v, key, data in enriched.edges(
        keys=True,
        data=True,
    ):

        original_length = raw[u][v][key]["length"]

        assert data["length"] == pytest.approx(
            original_length
        )

        expected_cost = (
            config.distance_weight
            * original_length
            / config.distance_reference_m
        )

        assert data["risk"] == 0.0

        assert data["combined_cost"] == pytest.approx(
            expected_cost
        )


def test_real_graph_all_edges_feasible(real_graphs):

    _, enriched = real_graphs

    feasible = create_feasible_graph(
        enriched
    )

    assert feasible.number_of_nodes() == 784
    assert feasible.number_of_edges() == 2134


def test_real_graph_summary(real_graphs):

    _, enriched = real_graphs

    config = load_optimization_config()

    report = summarize_graph(
        enriched,
        config,
    )

    assert report["integrity_passed"]
    assert report["invalid_cost_count"] == 0
    assert report["infeasible_edges"] == 0

    assert report["total_network_edge_cost"] == (
        pytest.approx(617.7513085998374)
    )