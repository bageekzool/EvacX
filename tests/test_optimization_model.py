import math

import pytest

from src.optimization_model import (
    OptimizationConfig,
    load_optimization_config,
    normalize_distance,
    normalize_risk,
    validate_risk,
    calculate_edge_cost,
    is_edge_feasible,
)


@pytest.fixture
def config():
    return OptimizationConfig(
        distance_weight=0.4,
        risk_weight=0.6,
        distance_reference_m=100.0,
        maximum_edge_risk=0.8,
    )


def test_load_configuration():
    config = load_optimization_config()

    assert isinstance(config, OptimizationConfig)

    assert (
        config.distance_weight
        + config.risk_weight
    ) == pytest.approx(1.0)


def test_default_weights(config):
    assert config.distance_weight == pytest.approx(0.4)
    assert config.risk_weight == pytest.approx(0.6)


@pytest.mark.parametrize(
    "length, expected",
    [
        (50.0, 0.5),
        (100.0, 1.0),
        (150.0, 1.5),
        (300.0, 3.0),
    ],
)
def test_distance_normalization(
    config,
    length,
    expected,
):
    result = normalize_distance(
        length,
        config,
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "length, risk, expected",
    [
        (100.0, 0.0, 0.0),
        (100.0, 0.5, 0.5),
        (200.0, 0.5, 1.0),
        (300.0, 1.0, 3.0),
    ],
)
def test_risk_normalization(
    config,
    length,
    risk,
    expected,
):
    result = normalize_risk(
        length,
        risk,
        config,
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "length, risk, expected",
    [
        (100.0, 0.0, 0.4),
        (150.0, 0.5, 1.05),
        (200.0, 0.9, 1.88),
        (100.0, 0.2, 0.52),
    ],
)
def test_edge_cost(
    config,
    length,
    risk,
    expected,
):
    result = calculate_edge_cost(
        length,
        risk,
        config,
    )

    assert result == pytest.approx(expected)


def test_cost_increases_with_risk(config):

    low_risk = calculate_edge_cost(
        100.0, 0.2, config
    )

    high_risk = calculate_edge_cost(
        100.0, 0.7, config
    )

    assert high_risk > low_risk


def test_cost_increases_with_length(config):

    short_edge = calculate_edge_cost(
        100.0, 0.5, config
    )

    long_edge = calculate_edge_cost(
        200.0, 0.5, config
    )

    assert long_edge == pytest.approx(
        2 * short_edge
    )


@pytest.mark.parametrize(
    "risk, is_open, expected",
    [
        (0.0, True, True),
        (0.5, True, True),
        (0.8, True, True),
        (0.8001, True, False),
        (1.0, True, False),
        (0.0, False, False),
        (0.5, False, False),
    ],
)
def test_edge_feasibility(
    config,
    risk,
    is_open,
    expected,
):
    result = is_edge_feasible(
        risk,
        is_open,
        config,
    )

    assert result is expected


@pytest.mark.parametrize(
    "risk",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_risk(risk):

    with pytest.raises(ValueError):
        validate_risk(risk)


@pytest.mark.parametrize(
    "length",
    [
        0,
        -10,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_distance(config, length):

    with pytest.raises(ValueError):
        normalize_distance(length, config)


@pytest.mark.parametrize(
    "parameters",
    [
        {"distance_weight": -0.1},
        {"risk_weight": 1.1},
        {"distance_weight": 0.8},
        {"distance_reference_m": 0},
        {"maximum_edge_risk": 1.5},
        {"maximum_edge_risk": math.nan},
    ],
)
def test_invalid_configuration(parameters):

    with pytest.raises(ValueError):
        OptimizationConfig(**parameters)


def test_invalid_availability(config):

    with pytest.raises(ValueError):
        is_edge_feasible(
            0.3,
            "open",
            config,
        )


def test_distance_only_strategy():

    config = OptimizationConfig(
        distance_weight=1.0,
        risk_weight=0.0,
    )

    cost = calculate_edge_cost(
        200.0,
        0.5,
        config,
    )

    assert cost == pytest.approx(2.0)


def test_risk_only_strategy():

    config = OptimizationConfig(
        distance_weight=0.0,
        risk_weight=1.0,
    )

    cost = calculate_edge_cost(
        200.0,
        0.5,
        config,
    )

    assert cost == pytest.approx(1.0)


def test_zero_risk_exposure(config):

    assert normalize_risk(
        250.0,
        0.0,
        config,
    ) == pytest.approx(0.0)


def test_cost_is_nonnegative(config):

    for length in [10, 50, 100, 200, 300]:

        for risk in [0, 0.2, 0.5, 0.8, 1]:

            cost = calculate_edge_cost(
                length,
                risk,
                config,
            )

            assert math.isfinite(cost)
            assert cost >= 0