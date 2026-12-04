import math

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
from src.astar import astar_search

from src.heuristic_cache import (
    GeographicCache,
)

from src.route_evaluator import (
    evaluate_route,
)

from src.risk_assignment import (
    apply_risk_snapshot,
)

from src.scenario_loader import (
    ScenarioDefinition,
)

from src.simulation_engine import (
    SimulationEngine,
)

from src.decision_policy import (
    PolicyConfig,
    evaluate_improvement,
)

from src.solution_selection import (
    SelectionPolicy,
    select_solution,
)


ALGORITHMS = [
    "dijkstra",
    "astar",
    "astar_cached",
]


@pytest.fixture
def config():

    return OptimizationConfig()


@pytest.fixture
def baseline(config):

    graph = nx.MultiDiGraph(
        crs="epsg:4326"
    )

    graph.add_node("A", x=0.000, y=0.000)
    graph.add_node("B", x=0.001, y=0.000)
    graph.add_node("C", x=0.002, y=0.000)
    graph.add_node("D", x=0.001, y=0.001)

    graph.add_edge(
        "A", "B", key=0, length=120.0
    )

    graph.add_edge(
        "A", "B", key=1, length=150.0
    )

    graph.add_edge(
        "B", "C", key=0, length=120.0
    )

    graph.add_edge(
        "A", "D", key=0, length=170.0
    )

    graph.add_edge(
        "D", "C", key=0, length=170.0
    )

    return enrich_graph(
        graph,
        config,
    )


@pytest.fixture
def scenario():

    return ScenarioDefinition(
        scenario_id="synthetic_test_v1",
        name="Synthetic integration test",
        description="Abstract graph validation",
        hazard_type="synthetic_test",
        intensities=(0.0, 0.3, 0.6, 1.0, 0.0),
    )


@pytest.fixture
def engine(baseline, config):

    return SimulationEngine(
        baseline_graph=baseline,
        config=config,
        center_latitude=0.0,
        center_longitude=0.0005,
        radius_m=100.0,
    )


def run_algorithm(
    graph,
    source,
    target,
    algorithm,
):

    if algorithm == "dijkstra":

        return dijkstra_search(
            graph,
            source,
            target,
        )

    if algorithm == "astar":

        return astar_search(
            graph,
            source,
            target,
        )

    if algorithm == "astar_cached":

        cache = GeographicCache(graph)

        return astar_search(
            graph,
            source,
            target,
            geographic_cache=cache,
        )

    raise ValueError(
        f"Unknown algorithm: {algorithm}"
    )


def reference_cost(
    graph,
    source,
    target,
):

    feasible_graph = create_feasible_graph(
        graph
    )

    try:

        return nx.dijkstra_path_length(
            feasible_graph,
            source,
            target,
            weight="combined_cost",
        )

    except nx.NetworkXNoPath:

        return None


def assert_reference_agreement(
    graph,
    result,
    source,
    target,
):

    expected = reference_cost(
        graph,
        source,
        target,
    )

    assert result.found == (
        expected is not None
    )

    if expected is None:

        assert result.node_path == []
        assert result.edge_path == []

        assert result.total_combined_cost is None

        return

    evaluation = evaluate_route(
        graph,
        source,
        target,
        result.edge_path,
    )

    assert evaluation.valid

    assert evaluation.feasible

    assert evaluation.total_combined_cost == (
        pytest.approx(expected)
    )

    assert result.total_combined_cost == (
        pytest.approx(expected)
    )

    assert evaluation.total_distance_m == (
        pytest.approx(
            result.total_distance_m
        )
    )


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
def test_baseline_reference(
    baseline,
    algorithm,
):

    result = run_algorithm(
        baseline,
        "A",
        "C",
        algorithm,
    )

    assert result.found

    assert_reference_agreement(
        baseline,
        result,
        "A",
        "C",
    )


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
@pytest.mark.parametrize(
    "step",
    range(5),
)
def test_temporal_reference(
    engine,
    scenario,
    algorithm,
    step,
):

    snapshot = engine.create_snapshot(
        scenario,
        step,
    )

    result = run_algorithm(
        snapshot.graph,
        "A",
        "C",
        algorithm,
    )

    assert_reference_agreement(
        snapshot.graph,
        result,
        "A",
        "C",
    )


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
def test_unreachable_case(
    baseline,
    config,
    algorithm,
):

    graph = apply_risk_snapshot(
        baseline,
        config,
        closed_edges={
            ("A", "B", 0),
            ("A", "B", 1),
            ("A", "D", 0),
        },
    )

    result = run_algorithm(
        graph,
        "A",
        "C",
        algorithm,
    )

    assert not result.found

    assert_reference_agreement(
        graph,
        result,
        "A",
        "C",
    )


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
def test_parallel_edge_consistency(
    baseline,
    algorithm,
):

    result = run_algorithm(
        baseline,
        "A",
        "C",
        algorithm,
    )

    assert result.found

    assert ("A", "B", 0) in result.edge_path

    assert ("A", "B", 1) not in result.edge_path

    assert_reference_agreement(
        baseline,
        result,
        "A",
        "C",
    )


@pytest.mark.parametrize(
    "algorithm",
    ALGORITHMS,
)
def test_zero_edge_solution(
    baseline,
    algorithm,
):

    result = run_algorithm(
        baseline,
        "A",
        "A",
        algorithm,
    )

    assert result.found

    assert result.edge_path == []

    assert result.total_combined_cost == (
        pytest.approx(0.0)
    )

    assert_reference_agreement(
        baseline,
        result,
        "A",
        "A",
    )


def test_snapshot_count(
    engine,
    scenario,
):

    snapshots = list(
        engine.iter_snapshots(
            scenario
        )
    )

    assert len(snapshots) == 5

    assert [
        snapshot.step
        for snapshot in snapshots
    ] == list(range(5))


def test_snapshot_topology(
    engine,
    scenario,
    baseline,
):

    for snapshot in engine.iter_snapshots(
        scenario
    ):

        assert set(snapshot.graph.nodes) == (
            set(baseline.nodes)
        )

        assert set(
            snapshot.graph.edges(keys=True)
        ) == set(
            baseline.edges(keys=True)
        )


def test_baseline_preserved(
    engine,
    scenario,
    baseline,
):

    original = {
        (u, v, key): data.copy()

        for u, v, key, data

        in baseline.edges(
            keys=True,
            data=True,
        )
    }

    list(
        engine.iter_snapshots(
            scenario
        )
    )

    for edge, expected in original.items():

        assert baseline.edges[edge] == expected

        assert (
            engine.baseline_graph().edges[edge]
            == expected
        )


def test_snapshot_independence(
    engine,
    scenario,
):

    first = engine.create_snapshot(
        scenario,
        0,
    )

    second = engine.create_snapshot(
        scenario,
        3,
    )

    original = first.graph.edges[
        "A", "B", 0
    ]["risk"]

    second.graph.edges[
        "A", "B", 0
    ]["risk"] = 0.99

    assert first.graph.edges[
        "A", "B", 0
    ]["risk"] == original


def test_repeated_snapshot(
    engine,
    scenario,
):

    first = engine.create_snapshot(
        scenario,
        2,
    )

    second = engine.create_snapshot(
        scenario,
        2,
    )

    for u, v, key, data in first.graph.edges(
        keys=True,
        data=True,
    ):

        assert second.graph.edges[
            u, v, key
        ] == data


@pytest.mark.parametrize(
    "step",
    range(5),
)
def test_objective_formula(
    engine,
    scenario,
    config,
    step,
):

    snapshot = engine.create_snapshot(
        scenario,
        step,
    )

    for _, _, _, data in snapshot.graph.edges(
        keys=True,
        data=True,
    ):

        normalized_distance = (
            data["length"]
            / config.distance_reference_m
        )

        normalized_risk = (
            data["risk"]
            * normalized_distance
        )

        expected = (
            config.distance_weight
            * normalized_distance
            +
            config.risk_weight
            * normalized_risk
        )

        assert math.isfinite(
            data["combined_cost"]
        )

        assert data["combined_cost"] == (
            pytest.approx(expected)
        )

        expected_feasible = (
            data["is_open"]
            and data["risk"]
            <= config.maximum_edge_risk
        )

        assert data["feasible"] == (
            expected_feasible
        )


@pytest.mark.parametrize(
    "policy",
    list(SelectionPolicy),
)
@pytest.mark.parametrize(
    "previous,candidate",
    [
        (10.0, 9.7),
        (10.0, 9.5),
        (10.0, 9.0),
        (10.0, 10.0),
        (10.0, 12.0),
        (0.0, 0.0),
        (0.0, 1.0),
    ],
)
def test_policy_component_agreement(
    policy,
    previous,
    candidate,
):

    config = PolicyConfig(
        improvement_threshold=0.05
    )

    evaluation = evaluate_improvement(
        previous,
        candidate,
        config,
    )

    selection = select_solution(
        previous,
        candidate,
        policy,
        config,
    )

    assert selection.selected_cost <= previous

    if policy == SelectionPolicy.ALWAYS_BEST:

        assert selection.selected_cost == (
            pytest.approx(
                min(previous, candidate)
            )
        )

    else:

        assert selection.changed == (
            evaluation.meets_threshold
        )