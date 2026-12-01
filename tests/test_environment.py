import sys
import importlib

import networkx as nx
import pytest


def test_python_version():
    assert sys.version_info[:2] == (3, 11)


def test_virtual_environment():
    assert sys.prefix != sys.base_prefix


@pytest.mark.parametrize(
    "package",
    [
        "osmnx",
        "networkx",
        "numpy",
        "pandas",
        "matplotlib",
        "geopandas",
        "shapely",
        "pyproj",
    ],
)
def test_required_package_import(package):
    module = importlib.import_module(package)
    assert module is not None


def test_directed_graph():
    graph = nx.MultiDiGraph()

    graph.add_edge(1, 2, length=100.0)

    assert graph.is_directed()
    assert graph.is_multigraph()
    assert graph.has_edge(1, 2)
    assert not graph.has_edge(2, 1)


def test_basic_shortest_path():
    graph = nx.MultiDiGraph()

    graph.add_edge("A", "B", length=100.0)
    graph.add_edge("B", "C", length=150.0)
    graph.add_edge("A", "C", length=400.0)

    route = nx.shortest_path(
        graph,
        source="A",
        target="C",
        weight="length",
        method="dijkstra",
    )

    distance = nx.shortest_path_length(
        graph,
        source="A",
        target="C",
        weight="length",
        method="dijkstra",
    )

    assert route == ["A", "B", "C"]
    assert distance == pytest.approx(250.0)