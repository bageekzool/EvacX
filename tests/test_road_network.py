import json
import math
import random
from pathlib import Path

import networkx as nx
import osmnx as ox
import pytest

from src.map_loader import load_config
from src.graph_utils import analyze_graph


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def config():
    return load_config()


@pytest.fixture(scope="module")
def road_graph(config):
    graph_path = PROJECT_ROOT / config["graphml_path"]

    assert graph_path.is_file(), "GraphML file missing"

    return ox.io.load_graphml(filepath=graph_path)


@pytest.fixture(scope="module")
def largest_scc(road_graph):
    return sorted(
        max(
            nx.strongly_connected_components(road_graph),
            key=len,
        )
    )


def test_graph_type(road_graph):
    assert isinstance(road_graph, nx.MultiDiGraph)
    assert road_graph.is_directed()
    assert road_graph.is_multigraph()


def test_graph_not_empty(road_graph):
    assert road_graph.number_of_nodes() > 0
    assert road_graph.number_of_edges() > 0


def test_snapshot_counts(road_graph):
    assert road_graph.number_of_nodes() == 784
    assert road_graph.number_of_edges() == 2134


def test_coordinate_reference_system(road_graph):
    assert str(road_graph.graph["crs"]).lower() == "epsg:4326"


def test_node_coordinates(road_graph):
    for node, data in road_graph.nodes(data=True):
        longitude = float(data["x"])
        latitude = float(data["y"])

        assert math.isfinite(longitude)
        assert math.isfinite(latitude)

        assert -180 <= longitude <= 180
        assert -90 <= latitude <= 90


def test_positive_edge_lengths(road_graph):
    for u, v, key, data in road_graph.edges(
        keys=True,
        data=True,
    ):
        length = float(data["length"])

        assert math.isfinite(length)
        assert length > 0


def test_oneway_attributes(road_graph):
    for _, _, _, data in road_graph.edges(
        keys=True,
        data=True,
    ):
        assert isinstance(data.get("oneway"), bool)


def test_metadata_consistency(road_graph, config):
    metadata_path = (
        PROJECT_ROOT / config["metadata_path"]
    )

    assert metadata_path.is_file()

    with metadata_path.open(
        "r", encoding="utf-8"
    ) as file:
        metadata = json.load(file)

    assert metadata["map_id"] == config["map_id"]

    assert metadata["nodes"] == (
        road_graph.number_of_nodes()
    )

    assert metadata["edges"] == (
        road_graph.number_of_edges()
    )

    assert metadata["configuration"] == config


def test_graph_audit(road_graph):
    report = analyze_graph(road_graph)

    assert report["integrity_passed"]
    assert report["invalid_length_count"] == 0
    assert report["unknown_oneway_edges"] == 0


def test_largest_strong_component(
    road_graph,
    largest_scc,
):
    assert len(largest_scc) == 770

    ratio = (
        len(largest_scc)
        / road_graph.number_of_nodes()
    )

    assert ratio >= 0.95


def test_sampled_reachability(
    road_graph,
    largest_scc,
):
    rng = random.Random(42)

    for _ in range(20):
        source, target = rng.sample(
            largest_scc, 2
        )

        assert nx.has_path(
            road_graph,
            source,
            target,
        )

        assert nx.has_path(
            road_graph,
            target,
            source,
        )


def test_alternative_route(
    road_graph,
    largest_scc,
):
    rng = random.Random(42)

    original_nodes = road_graph.number_of_nodes()
    original_edges = road_graph.number_of_edges()

    alternatives_found = 0

    for _ in range(20):
        source, target = rng.sample(
            largest_scc, 2
        )

        route = nx.dijkstra_path(
            road_graph,
            source,
            target,
            weight="length",
        )

        original_distance = nx.dijkstra_path_length(
            road_graph,
            source,
            target,
            weight="length",
        )

        middle = (len(route) - 1) // 2

        u = route[middle]
        v = route[middle + 1]

        edge_key = min(
            road_graph[u][v],
            key=lambda k: road_graph[u][v][k]["length"],
        )

        modified_graph = road_graph.copy()

        modified_graph.remove_edge(
            u, v, edge_key
        )

        assert not modified_graph.has_edge(
            u, v, edge_key
        )

        if nx.has_path(
            modified_graph,
            source,
            target,
        ):
            new_distance = nx.dijkstra_path_length(
                modified_graph,
                source,
                target,
                weight="length",
            )

            assert (
                new_distance >= original_distance
                or math.isclose(
                    new_distance,
                    original_distance,
                    rel_tol=1e-9,
                )
            )

            alternatives_found += 1

    print(
        f"\nAlternative routes found: "
        f"{alternatives_found}/20"
    )

    assert alternatives_found > 0

    assert road_graph.number_of_nodes() == original_nodes
    assert road_graph.number_of_edges() == original_edges


def test_no_path_handling():
    graph = nx.MultiDiGraph()

    graph.add_edge("A", "B", length=100)
    graph.add_node("C")

    with pytest.raises(nx.NetworkXNoPath):
        nx.dijkstra_path(
            graph,
            "A",
            "C",
            weight="length",
        )