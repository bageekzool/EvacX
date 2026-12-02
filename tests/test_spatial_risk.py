import math

import networkx as nx
import pytest

from src.risk_model import RiskParameters

from src.spatial_risk import (
    SyntheticRiskSource,
    SpatialRiskMapper,
    validate_coordinates,
    calculate_midpoint,
)

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.risk_assignment import (
    apply_risk_snapshot,
)


@pytest.fixture
def graph():

    graph = nx.MultiDiGraph(
        crs="EPSG:4326"
    )

    graph.add_node(
        "A", y=0.0, x=0.0
    )

    graph.add_node(
        "B", y=0.0, x=0.002
    )

    graph.add_node(
        "C", y=0.0, x=0.020
    )

    graph.add_edge(
        "A", "B", length=222.4
    )

    graph.add_edge(
        "B", "A", length=222.4
    )

    graph.add_edge(
        "B", "C", length=2001.5
    )

    return graph


@pytest.fixture
def source():

    return SyntheticRiskSource(
        latitude=0.0,
        longitude=0.001,
        parameters=RiskParameters(
            radius_m=300.0,
            intensity=1.0,
        ),
    )


def test_valid_coordinates():

    assert validate_coordinates(
        20, 30
    ) == (20.0, 30.0)


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (91, 0),
        (-91, 0),
        (0, 181),
        (0, -181),
        (math.nan, 0),
        (0, math.inf),
    ],
)
def test_invalid_coordinates(
    latitude, longitude
):

    with pytest.raises(ValueError):

        validate_coordinates(
            latitude,
            longitude,
        )


def test_midpoint():

    midpoint = calculate_midpoint(
        (0, 0),
        (0, 0.002),
    )

    assert midpoint == pytest.approx(
        (0, 0.001)
    )


def test_antimeridian_midpoint():

    midpoint = calculate_midpoint(
        (10, 179),
        (10, -179),
    )

    assert midpoint[0] == 10

    assert abs(
        midpoint[1]
    ) == pytest.approx(180)


def test_mapper_structure(graph):

    mapper = SpatialRiskMapper(graph)

    assert len(
        mapper.node_coordinates
    ) == 3

    assert len(
        mapper.edge_midpoints
    ) == 3


def test_invalid_graph():

    with pytest.raises(TypeError):

        SpatialRiskMapper(
            nx.Graph()
        )


def test_invalid_crs(graph):

    graph.graph["crs"] = "EPSG:3857"

    with pytest.raises(ValueError):

        SpatialRiskMapper(graph)


def test_missing_coordinates(graph):

    del graph.nodes["A"]["x"]

    with pytest.raises(ValueError):

        SpatialRiskMapper(graph)


def test_invalid_source():

    with pytest.raises(TypeError):

        SyntheticRiskSource(
            latitude=0,
            longitude=0,
            parameters=None,
        )


def test_no_sources(graph):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        []
    )

    assert len(risks) == 3

    assert all(
        risk == 0.0
        for risk in risks.values()
    )


def test_center_risk(graph, source):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert risks[
        ("A", "B", 0)
    ] == pytest.approx(1.0)


def test_far_edge(graph, source):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert risks[
        ("B", "C", 0)
    ] == 0.0


def test_reverse_edge(graph, source):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert risks[
        ("A", "B", 0)
    ] == pytest.approx(
        risks[("B", "A", 0)]
    )


def test_all_edges_present(graph, source):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert set(risks) == set(
        graph.edges(keys=True)
    )


def test_bounded_risks(graph, source):

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert all(
        0 <= risk <= 1
        for risk in risks.values()
    )


def test_multiple_sources(graph, source):

    second = SyntheticRiskSource(
        latitude=0.0,
        longitude=0.011,
        parameters=RiskParameters(
            radius_m=300,
            intensity=0.5,
        ),
    )

    mapper = SpatialRiskMapper(graph)

    first_risks = (
        mapper.calculate_edge_risks(
            [source]
        )
    )

    second_risks = (
        mapper.calculate_edge_risks(
            [second]
        )
    )

    combined = mapper.calculate_edge_risks(
        [source, second]
    )

    for edge in combined:

        assert combined[edge] == max(
            first_risks[edge],
            second_risks[edge],
        )


def test_radius_change(graph, source):

    mapper = SpatialRiskMapper(graph)

    expanded = SyntheticRiskSource(
        latitude=source.latitude,
        longitude=source.longitude,
        parameters=RiskParameters(
            radius_m=2000,
            intensity=1.0,
        ),
    )

    original_risks = (
        mapper.calculate_edge_risks(
            [source]
        )
    )

    expanded_risks = (
        mapper.calculate_edge_risks(
            [expanded]
        )
    )

    for edge in original_risks:

        assert (
            expanded_risks[edge]
            >= original_risks[edge]
        )


def test_parallel_edges(graph, source):

    graph.add_edge(
        "A", "B", length=230
    )

    mapper = SpatialRiskMapper(graph)

    risks = mapper.calculate_edge_risks(
        [source]
    )

    assert ("A", "B", 0) in risks
    assert ("A", "B", 1) in risks

    assert risks[
        ("A", "B", 0)
    ] == pytest.approx(
        risks[("A", "B", 1)]
    )


def test_original_graph_unchanged(
    graph, source
):

    original = graph.copy()

    mapper = SpatialRiskMapper(graph)

    mapper.calculate_edge_risks(
        [source]
    )

    assert nx.utils.graphs_equal(
        graph, original
    )


def test_assignment_integration(
    graph, source
):

    config = OptimizationConfig()

    baseline = enrich_graph(
        graph, config
    )

    mapper = SpatialRiskMapper(
        baseline
    )

    risks = mapper.calculate_edge_risks(
        [source]
    )

    snapshot = apply_risk_snapshot(
        baseline,
        config,
        edge_risks=risks,
    )

    affected = snapshot["A"]["B"][0]

    unaffected = snapshot["B"]["C"][0]

    assert affected["risk"] == (
        pytest.approx(1.0)
    )

    assert affected["feasible"] is False

    assert unaffected["risk"] == 0.0

    assert unaffected["feasible"] is True

    assert baseline["A"]["B"][0]["risk"] == 0