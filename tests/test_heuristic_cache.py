import random

import networkx as nx
import pytest

from src.heuristic_cache import GeographicCache

from src.heuristics import (
    create_admissible_heuristic,
)

from src.optimization_model import (
    OptimizationConfig,
    calculate_edge_cost,
    normalize_risk,
    is_edge_feasible,
)

from src.graph_costs import (
    create_feasible_graph,
    enrich_graph,
)

from src.astar import astar_search
from src.dijkstra import dijkstra_search

from experiments.astar_demo import create_demo_graph


@pytest.fixture
def graph():
    return enrich_graph(
        create_demo_graph(),
        OptimizationConfig(),
    )


def test_cache_structure(graph):
    cache = GeographicCache(graph)

    assert cache.valid
    assert cache.is_compatible(graph)

    assert len(cache.coordinates) == 100
    assert len(cache.edge_distances) == 360


def test_heuristic_equivalence(graph):
    cache = GeographicCache(graph)

    target = (9, 9)

    original, original_factor = (
        create_admissible_heuristic(
            graph, target
        )
    )

    cached, cached_factor = (
        cache.create_heuristic(
            graph, target
        )
    )

    assert cached_factor == pytest.approx(
        original_factor
    )

    for node in graph.nodes():
        assert cached(node) == pytest.approx(
            original(node)
        )


def test_cached_astar_optimality(graph):
    cache = GeographicCache(graph)

    source = (0, 0)
    target = (9, 9)

    original = astar_search(
        graph, source, target
    )

    cached = astar_search(
        graph,
        source,
        target,
        geographic_cache=cache,
    )

    reference = nx.dijkstra_path_length(
        graph,
        source,
        target,
        weight="combined_cost",
    )

    assert original.found
    assert cached.found
    assert cached.algorithm == "A* Cached"

    assert cached.total_combined_cost == (
        pytest.approx(reference)
    )

    assert cached.total_combined_cost == (
        pytest.approx(
            original.total_combined_cost
        )
    )


def test_changed_coordinates(graph):
    cache = GeographicCache(graph)

    graph.nodes[(0, 0)]["x"] += 0.001

    assert not cache.is_compatible(graph)

    heuristic, factor = cache.create_heuristic(
        graph, (9, 9)
    )

    assert factor == 0.0
    assert heuristic((0, 0)) == 0.0


def test_new_edge(graph):
    cache = GeographicCache(graph)

    graph.add_edge(
        (0, 0),
        (9, 9),
        length=1000.0,
    )

    assert not cache.is_compatible(graph)


def test_removed_edge(graph):
    cache = GeographicCache(graph)

    edge = next(iter(graph.edges(keys=True)))

    graph.remove_edge(*edge)

    assert cache.is_compatible(graph)


def test_invalid_crs(graph):
    graph.graph["crs"] = "epsg:3857"

    cache = GeographicCache(graph)

    assert not cache.valid

    heuristic, factor = cache.create_heuristic(
        graph, (9, 9)
    )

    assert factor == 0.0
    assert heuristic((0, 0)) == 0.0


def test_zero_cost_factor(graph):
    cache = GeographicCache(graph)

    for _, _, _, data in graph.edges(
        keys=True,
        data=True,
    ):
        data["combined_cost"] = 0.0

    heuristic, factor = cache.create_heuristic(
        graph, (9, 9)
    )

    assert factor == 0.0

    for node in graph.nodes():
        assert heuristic(node) == 0.0


def test_factor_updated_after_cost_change(graph):
    cache = GeographicCache(graph)

    target = (9, 9)

    _, old_factor = cache.create_heuristic(
        graph, target
    )

    config = OptimizationConfig(
        distance_weight=0.2,
        risk_weight=0.8,
    )

    changed_graph = enrich_graph(
        graph, config
    )

    _, new_factor = cache.create_heuristic(
        changed_graph, target
    )

    assert new_factor < old_factor

    assert new_factor == pytest.approx(
        old_factor * 0.5
    )


def test_source_equals_target(graph):
    cache = GeographicCache(graph)

    result = astar_search(
        graph,
        (0, 0),
        (0, 0),
        geographic_cache=cache,
    )

    assert result.found
    assert result.total_combined_cost == 0.0
    assert result.edge_path == []


@pytest.mark.parametrize("seed", range(20))
def test_dynamic_cost_snapshots(graph, seed):
    cache = GeographicCache(graph)

    rng = random.Random(seed)
    config = OptimizationConfig()

    for _, _, _, data in graph.edges(
        keys=True,
        data=True,
    ):
        risk = rng.uniform(0, 1)
        is_open = rng.random() > 0.15

        data["risk"] = risk
        data["is_open"] = is_open

        data["risk_cost"] = normalize_risk(
            data["length"],
            risk,
            config,
        )

        data["combined_cost"] = (
            calculate_edge_cost(
                data["length"],
                risk,
                config,
            )
        )

        data["feasible"] = is_edge_feasible(
            risk,
            is_open,
            config,
        )

    assert cache.is_compatible(graph)

    source = (0, 0)
    target = (9, 9)

    feasible = create_feasible_graph(graph)

    cached = astar_search(
        graph,
        source,
        target,
        geographic_cache=cache,
    )

    original = astar_search(
        graph, source, target
    )

    dijkstra = dijkstra_search(
        graph, source, target
    )

    if not nx.has_path(
        feasible, source, target
    ):
        assert not cached.found
        assert not original.found
        assert not dijkstra.found
        return

    reference = nx.dijkstra_path_length(
        feasible,
        source,
        target,
        weight="combined_cost",
    )

    assert cached.found
    assert original.found
    assert dijkstra.found

    assert cached.total_combined_cost == (
        pytest.approx(reference)
    )

    assert cached.total_combined_cost == (
        pytest.approx(
            original.total_combined_cost
        )
    )

    assert cached.total_combined_cost == (
        pytest.approx(
            dijkstra.total_combined_cost
        )
    )

    for u, v, key in cached.edge_path:
        assert graph[u][v][key]["feasible"]

    heuristic, _ = cache.create_heuristic(
        graph, target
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