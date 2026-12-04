import math

import pytest

from dataclasses import FrozenInstanceError

from src.decision_policy import (
    PolicyConfig,
    ImprovementEvaluation,
    evaluate_improvement,
    validate_cost,
)


@pytest.fixture
def config():

    return PolicyConfig(
        improvement_threshold=0.05
    )


def test_default_threshold():

    assert PolicyConfig().improvement_threshold == 0.05


@pytest.mark.parametrize(
    "threshold",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_threshold(threshold):

    with pytest.raises(ValueError):

        PolicyConfig(
            improvement_threshold=threshold
        )


@pytest.mark.parametrize(
    "threshold",
    [0.0, 0.05, 0.1, 0.5, 1.0],
)
def test_valid_threshold(threshold):

    config = PolicyConfig(
        improvement_threshold=threshold
    )

    assert config.improvement_threshold == threshold


@pytest.mark.parametrize(
    "cost",
    [
        -1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_cost(cost):

    with pytest.raises(ValueError):

        validate_cost(cost)


@pytest.mark.parametrize(
    "cost",
    [0.0, 1.0, 10.0, 1000.0],
)
def test_valid_cost(cost):

    assert validate_cost(cost) == cost


def test_result_type(config):

    result = evaluate_improvement(
        10, 9, config
    )

    assert isinstance(
        result,
        ImprovementEvaluation,
    )


@pytest.mark.parametrize(
    "previous, candidate, expected",
    [
        (10.0, 9.7, 0.03),
        (10.0, 9.5, 0.05),
        (10.0, 9.0, 0.10),
        (10.0, 10.0, 0.0),
        (10.0, 12.0, -0.20),
        (10.0, 0.0, 1.0),
    ],
)
def test_relative_improvement(
    config,
    previous,
    candidate,
    expected,
):

    result = evaluate_improvement(
        previous,
        candidate,
        config,
    )

    assert result.relative_improvement == (
        pytest.approx(expected)
    )


@pytest.mark.parametrize(
    "previous, candidate, expected",
    [
        (10, 9.7, False),
        (10, 9.5, True),
        (10, 9.0, True),
        (10, 10.0, False),
        (10, 12.0, False),
        (10, 0.0, True),
    ],
)
def test_threshold_decision(
    config,
    previous,
    candidate,
    expected,
):

    result = evaluate_improvement(
        previous,
        candidate,
        config,
    )

    assert result.meets_threshold is expected


def test_absolute_improvement(config):

    result = evaluate_improvement(
        20.0, 15.0, config
    )

    assert result.absolute_improvement == 5.0


def test_zero_costs(config):

    result = evaluate_improvement(
        0.0, 0.0, config
    )

    assert result.relative_improvement == 0.0
    assert not result.strictly_better
    assert not result.meets_threshold


def test_zero_previous_cost(config):

    result = evaluate_improvement(
        0.0, 1.0, config
    )

    assert result.relative_improvement is None
    assert not result.meets_threshold


def test_equal_costs_zero_threshold():

    config = PolicyConfig(0.0)

    result = evaluate_improvement(
        10.0, 10.0, config
    )

    assert not result.meets_threshold


def test_positive_improvement_zero_threshold():

    config = PolicyConfig(0.0)

    result = evaluate_improvement(
        10.0, 9.99, config
    )

    assert result.meets_threshold


def test_full_improvement():

    config = PolicyConfig(1.0)

    result = evaluate_improvement(
        10.0, 0.0, config
    )

    assert result.meets_threshold


def test_floating_point_tolerance(config):

    result = evaluate_improvement(
        0.3, 0.1 + 0.2, config
    )

    assert not result.strictly_better
    assert not result.meets_threshold


def test_invalid_config():

    with pytest.raises(TypeError):

        evaluate_improvement(
            10, 9, None
        )


def test_config_immutability(config):

    with pytest.raises(FrozenInstanceError):

        config.improvement_threshold = 0.9


def test_reproducibility(config):

    first = evaluate_improvement(
        10, 9, config
    )

    second = evaluate_improvement(
        10, 9, config
    )

    assert first == second