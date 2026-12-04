import math

import pytest

from dataclasses import FrozenInstanceError

from src.decision_policy import PolicyConfig

from src.solution_selection import (
    SelectionPolicy,
    SelectionResult,
    select_solution,
)


@pytest.fixture
def config():

    return PolicyConfig(
        improvement_threshold=0.05
    )


def test_result_type(config):

    result = select_solution(
        10,
        9,
        config=config,
    )

    assert isinstance(
        result,
        SelectionResult,
    )


@pytest.mark.parametrize(
    "candidate, expected",
    [
        (9.7, True),
        (9.5, True),
        (9.0, True),
        (10.0, False),
        (12.0, False),
        (0.0, True),
    ],
)
def test_always_best(
    config,
    candidate,
    expected,
):

    result = select_solution(
        10,
        candidate,
        SelectionPolicy.ALWAYS_BEST,
        config,
    )

    assert result.changed is expected


@pytest.mark.parametrize(
    "candidate, expected",
    [
        (9.7, False),
        (9.5, True),
        (9.0, True),
        (10.0, False),
        (12.0, False),
        (0.0, True),
    ],
)
def test_threshold_based(
    config,
    candidate,
    expected,
):

    result = select_solution(
        10,
        candidate,
        SelectionPolicy.THRESHOLD_BASED,
        config,
    )

    assert result.changed is expected


@pytest.mark.parametrize(
    "policy, expected",
    [
        (SelectionPolicy.ALWAYS_BEST, 9.7),
        (SelectionPolicy.THRESHOLD_BASED, 10.0),
    ],
)
def test_selected_cost(
    config,
    policy,
    expected,
):

    result = select_solution(
        10,
        9.7,
        policy,
        config,
    )

    assert result.selected_cost == (
        pytest.approx(expected)
    )


def test_below_threshold(config):

    result = select_solution(
        10,
        9.7,
        config=config,
    )

    assert result.reason == (
        "below_threshold"
    )

    assert result.selected == "previous"


def test_threshold_met(config):

    result = select_solution(
        10,
        9.5,
        config=config,
    )

    assert result.reason == (
        "threshold_met"
    )

    assert result.selected == "candidate"


def test_better_candidate(config):

    result = select_solution(
        10,
        9.9,
        SelectionPolicy.ALWAYS_BEST,
        config,
    )

    assert result.reason == (
        "better_candidate"
    )


def test_no_strict_improvement(config):

    result = select_solution(
        10,
        10,
        config=config,
    )

    assert result.reason == (
        "no_strict_improvement"
    )


@pytest.mark.parametrize(
    "policy",
    list(SelectionPolicy),
)
def test_zero_costs(config, policy):

    result = select_solution(
        0,
        0,
        policy,
        config,
    )

    assert not result.changed

    assert result.selected_cost == 0

    assert result.relative_improvement == 0


def test_zero_previous_cost(config):

    result = select_solution(
        0,
        1,
        config=config,
    )

    assert not result.changed

    assert result.selected_cost == 0

    assert result.relative_improvement is None


def test_zero_threshold():

    result = select_solution(
        10,
        9.99,
        config=PolicyConfig(0.0),
    )

    assert result.changed


def test_full_threshold():

    result = select_solution(
        10,
        0,
        config=PolicyConfig(1.0),
    )

    assert result.changed


@pytest.mark.parametrize(
    "cost",
    [
        -1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_previous_cost(
    config,
    cost,
):

    with pytest.raises(ValueError):

        select_solution(
            cost,
            10,
            config=config,
        )


@pytest.mark.parametrize(
    "cost",
    [
        -1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_candidate_cost(
    config,
    cost,
):

    with pytest.raises(ValueError):

        select_solution(
            10,
            cost,
            config=config,
        )


def test_invalid_policy(config):

    with pytest.raises(ValueError):

        select_solution(
            10,
            9,
            policy="unknown",
            config=config,
        )


def test_invalid_config():

    with pytest.raises(TypeError):

        select_solution(
            10,
            9,
            config="invalid",
        )


def test_default_configuration():

    result = select_solution(
        10,
        9.7,
    )

    assert result.policy == (
        "threshold_based"
    )

    assert not result.changed


def test_string_policy(config):

    result = select_solution(
        10,
        9.7,
        policy="always_best",
        config=config,
    )

    assert result.changed


def test_floating_point_tolerance(config):

    result = select_solution(
        0.3,
        0.1 + 0.2,
        config=config,
    )

    assert not result.changed


def test_immutable_result(config):

    result = select_solution(
        10,
        9,
        config=config,
    )

    with pytest.raises(FrozenInstanceError):

        result.changed = False


def test_reproducibility(config):

    first = select_solution(
        10,
        9.7,
        config=config,
    )

    second = select_solution(
        10,
        9.7,
        config=config,
    )

    assert first == second


@pytest.mark.parametrize(
    "policy",
    list(SelectionPolicy),
)
def test_selected_cost_never_worse(
    config,
    policy,
):

    for candidate in [
        0, 5, 9.5, 9.9, 10, 12, 20
    ]:

        result = select_solution(
            10,
            candidate,
            policy,
            config,
        )

        assert result.selected_cost <= 10