import math

import networkx as nx
import pytest

from src.graph_costs import enrich_graph

from src.optimization_model import (
    OptimizationConfig,
)

from src.scenario_loader import (
    ScenarioDefinition,
    get_scenario,
)

from src.simulation_engine import (
    SimulationEngine,
    SimulationSnapshot,
)


@pytest.fixture
def config():

    return OptimizationConfig()


@pytest.fixture
def graph(config):

    raw = nx.MultiDiGraph(
        crs="EPSG:4326"
    )

    raw.add_node(
        "A", y=0.0, x=0.0
    )

    raw.add_node(
        "B", y=0.0, x=0.002
    )

    raw.add_node(
        "C", y=0.0, x=0.020
    )

    raw.add_edge(
        "A", "B", length=222.4
    )

    raw.add_edge(
        "B", "A", length=222.4
    )

    raw.add_edge(
        "B", "C", length=2001.5
    )

    return enrich_graph(raw, config)


@pytest.fixture
def engine(graph, config):

    return SimulationEngine(
        baseline_graph=graph,
        config=config,
        center_latitude=0.0,
        center_longitude=0.001,
        radius_m=300.0,
    )


@pytest.fixture
def scenario():

    return ScenarioDefinition(
        scenario_id="simulation_test",
        name="Simulation test",
        description="Synthetic test fixture",
        hazard_type="synthetic_fire",
        intensities=(
            0.0, 0.5, 1.0, 0.3, 0.0
        ),
    )


def test_engine_structure(engine):

    summary = engine.summary()

    assert summary["nodes"] == 3

    assert summary["edges"] == 3

    assert summary["radius_m"] == 300

    assert summary["simulation_only"] is True


def test_snapshot_type(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 0
    )

    assert isinstance(
        snapshot,
        SimulationSnapshot,
    )

    assert isinstance(
        snapshot.graph,
        nx.MultiDiGraph,
    )


def test_snapshot_metadata(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 2
    )

    assert snapshot.step == 2

    assert snapshot.intensity == 1.0

    assert snapshot.scenario_id == (
        "simulation_test"
    )


def test_zero_intensity(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 0
    )

    assert all(
        data["risk"] == 0.0
        for _, _, _, data in snapshot.graph.edges(
            keys=True,
            data=True,
        )
    )


@pytest.mark.parametrize(
    "step, expected",
    [
        (0, 0.0),
        (1, 0.5),
        (2, 1.0),
        (3, 0.3),
        (4, 0.0),
    ],
)
def test_temporal_risk(
    engine,
    scenario,
    step,
    expected,
):

    snapshot = engine.create_snapshot(
        scenario, step
    )

    risk = snapshot.graph[
        "A"
    ]["B"][0]["risk"]

    assert risk == pytest.approx(expected)


def test_far_edge(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 2
    )

    assert snapshot.graph[
        "B"
    ]["C"][0]["risk"] == 0.0


def test_high_risk_constraint(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 2
    )

    data = snapshot.graph["A"]["B"][0]

    assert data["risk"] == pytest.approx(1)

    assert data["feasible"] is False

    assert data["is_open"] is True


def test_recovery(engine, scenario):

    high = engine.create_snapshot(
        scenario, 2
    )

    recovered = engine.create_snapshot(
        scenario, 4
    )

    assert high.graph[
        "A"
    ]["B"][0]["feasible"] is False

    assert recovered.graph[
        "A"
    ]["B"][0]["feasible"] is True


def test_cost_update(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 1
    )

    data = snapshot.graph["A"]["B"][0]

    expected = (
        222.4 / 100
    ) * (0.4 + 0.6 * 0.5)

    assert data["combined_cost"] == (
        pytest.approx(expected)
    )


def test_topology_preserved(
    engine,
    scenario,
    graph,
):

    snapshot = engine.create_snapshot(
        scenario, 2
    )

    assert set(snapshot.graph.nodes()) == (
        set(graph.nodes())
    )

    assert set(
        snapshot.graph.edges(keys=True)
    ) == set(graph.edges(keys=True))


def test_baseline_preserved(
    engine,
    graph,
    scenario,
):

    original = graph.copy()

    list(engine.iter_snapshots(scenario))

    assert nx.utils.graphs_equal(
        graph,
        original,
    )

    assert nx.utils.graphs_equal(
        engine.baseline_graph(),
        original,
    )


def test_snapshot_independence(
    engine,
    scenario,
):

    first = engine.create_snapshot(
        scenario, 1
    )

    second = engine.create_snapshot(
        scenario, 1
    )

    first.graph["A"]["B"][0]["risk"] = 0.9

    assert second.graph[
        "A"
    ]["B"][0]["risk"] == pytest.approx(0.5)


def test_input_independence(
    graph,
    engine,
    scenario,
):

    graph["A"]["B"][0]["length"] = 9999

    snapshot = engine.create_snapshot(
        scenario, 0
    )

    assert snapshot.graph[
        "A"
    ]["B"][0]["length"] == 222.4


def test_iteration_order(engine, scenario):

    snapshots = list(
        engine.iter_snapshots(scenario)
    )

    assert len(snapshots) == 5

    assert [
        snapshot.step
        for snapshot in snapshots
    ] == list(range(5))


def test_record(engine, scenario):

    snapshot = engine.create_snapshot(
        scenario, 1
    )

    record = snapshot.to_record()

    assert record["step"] == 1

    assert record["intensity"] == 0.5

    assert record["total_edges"] == 3

    assert record["simulation_only"] is True

    assert "graph" not in record


def test_reproducibility(engine, scenario):

    first = engine.create_snapshot(
        scenario, 2
    )

    second = engine.create_snapshot(
        scenario, 2
    )

    assert nx.utils.graphs_equal(
        first.graph,
        second.graph,
    )

    assert first.statistics == second.statistics


def test_invalid_graph(config):

    with pytest.raises(TypeError):

        SimulationEngine(
            nx.Graph(),
            config,
            0,
            0,
            300,
        )


def test_invalid_config(graph):

    with pytest.raises(TypeError):

        SimulationEngine(
            graph,
            None,
            0,
            0,
            300,
        )


@pytest.mark.parametrize(
    "radius",
    [
        0,
        -100,
        math.nan,
        math.inf,
    ],
)
def test_invalid_radius(
    graph,
    config,
    radius,
):

    with pytest.raises(ValueError):

        SimulationEngine(
            graph,
            config,
            0,
            0,
            radius,
        )


def test_invalid_center(graph, config):

    with pytest.raises(ValueError):

        SimulationEngine(
            graph,
            config,
            100,
            0,
            300,
        )


def test_invalid_scenario(engine):

    with pytest.raises(TypeError):

        engine.create_snapshot(
            None, 0
        )


def test_negative_step(engine, scenario):

    with pytest.raises(ValueError):

        engine.create_snapshot(
            scenario, -1
        )


def test_out_of_range_step(engine, scenario):

    with pytest.raises(IndexError):

        engine.create_snapshot(
            scenario, 5
        )


@pytest.mark.parametrize(
    "scenario_id",
    [
        "fire_increasing_v1",
        "fire_recovery_v1",
        "fire_fluctuating_v1",
    ],
)
def test_default_scenario_integration(
    engine,
    scenario_id,
):

    scenario = get_scenario(
        scenario_id
    )

    snapshots = list(
        engine.iter_snapshots(scenario)
    )

    assert len(snapshots) == 7

    for snapshot in snapshots:

        assert snapshot.statistics[
            "total_edges"
        ] == 3

        assert 0 <= snapshot.intensity <= 1

        assert all(
            0 <= data["risk"] <= 1
            for _, _, _, data
            in snapshot.graph.edges(
                keys=True,
                data=True,
            )
        )