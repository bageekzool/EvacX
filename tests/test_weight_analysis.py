import pytest

from src.weight_analysis import (
    WeightCombination,
    generate_weight_combinations,
    calculate_weighted_objective,
)


@pytest.mark.parametrize("i", range(11))
def test_valid_weight_combinations(i):

    weights = WeightCombination(
        i / 10,
        (10 - i) / 10,
    )

    assert weights.distance_weight >= 0
    assert weights.risk_weight >= 0

    assert (
        weights.distance_weight
        + weights.risk_weight
    ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "distance,risk",
    [
        (-0.1, 1.1),
        (1.1, -0.1),
        (0.4, 0.4),
        (0.7, 0.7),
        (0, 0),
        (1, 1),
        (float("nan"), 0.5),
        (float("inf"), 0.5),
        (0.5, float("nan")),
        (0.5, float("inf")),
    ],
)
def test_invalid_weights(distance, risk):

    with pytest.raises(ValueError):
        WeightCombination(distance, risk)


@pytest.mark.parametrize(
    "divisions",
    [1, 2, 4, 5, 10, 20, 100],
)
def test_generation_count(divisions):

    combinations = generate_weight_combinations(
        divisions
    )

    assert len(combinations) == divisions + 1

    assert combinations[0].distance_weight == 0
    assert combinations[-1].distance_weight == 1

    assert len({
        item.identifier
        for item in combinations
    }) == len(combinations)

    for weights in combinations:

        assert (
            weights.distance_weight
            + weights.risk_weight
        ) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "divisions",
    [0, -1, -10],
)
def test_invalid_divisions(divisions):

    with pytest.raises(ValueError):
        generate_weight_combinations(divisions)


@pytest.mark.parametrize(
    "divisions",
    [True, 2.5, "10", None],
)
def test_invalid_division_type(divisions):

    with pytest.raises(TypeError):
        generate_weight_combinations(divisions)


@pytest.mark.parametrize(
    "distance,risk,alpha,beta,expected",
    [
        (10, 5, 1.0, 0.0, 10),
        (10, 5, 0.0, 1.0, 5),
        (10, 5, 0.5, 0.5, 7.5),
        (10, 5, 0.4, 0.6, 7),
        (10, 5, 0.6, 0.4, 8),
        (0, 0, 0.4, 0.6, 0),
        (5, 5, 0.4, 0.6, 5),
        (0, 10, 0.4, 0.6, 6),
        (10, 0, 0.4, 0.6, 4),
    ],
)
def test_weighted_objective(
    distance, risk, alpha, beta, expected
):

    weights = WeightCombination(alpha, beta)

    result = calculate_weighted_objective(
        distance,
        risk,
        weights,
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "distance,risk",
    [
        (-1, 5),
        (5, -1),
        (float("nan"), 5),
        (5, float("nan")),
        (float("inf"), 5),
        (5, float("inf")),
    ],
)
def test_invalid_objective_values(distance, risk):

    with pytest.raises(ValueError):

        calculate_weighted_objective(
            distance,
            risk,
            WeightCombination(0.4, 0.6),
        )


def test_invalid_weight_type():

    with pytest.raises(TypeError):

        calculate_weighted_objective(
            10,
            5,
            (0.4, 0.6),
        )


def test_default_combination_exists():

    combinations = generate_weight_combinations()

    assert WeightCombination(
        0.4, 0.6
    ) in combinations


def test_serialization():

    weights = WeightCombination(0.4, 0.6)

    assert weights.to_dict() == {
        "weight_id": "d0.4_r0.6",
        "distance_weight": 0.4,
        "risk_weight": 0.6,
    }


def test_immutability():

    weights = WeightCombination(0.4, 0.6)

    with pytest.raises(AttributeError):
        weights.distance_weight = 0.8


def test_reproducibility():

    assert (
        generate_weight_combinations()
        == generate_weight_combinations()
    )