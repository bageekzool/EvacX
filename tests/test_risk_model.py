import math

import pytest

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
    combine_risks,
)


@pytest.fixture
def parameters():

    return RiskParameters(
        radius_m=300.0,
        intensity=1.0,
    )


@pytest.mark.parametrize(
    "distance, expected",
    [
        (0, 1.0),
        (30, 0.9),
        (60, 0.8),
        (150, 0.5),
        (240, 0.2),
        (300, 0.0),
        (400, 0.0),
        (1000, 0.0),
    ],
)
def test_known_risk_values(
    parameters,
    distance,
    expected,
):

    result = calculate_spatial_risk(
        distance,
        parameters,
    )

    assert result == pytest.approx(
        expected
    )


@pytest.mark.parametrize(
    "radius",
    [
        0,
        -10,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_radius(radius):

    with pytest.raises(ValueError):

        RiskParameters(
            radius_m=radius,
            intensity=1.0,
        )


@pytest.mark.parametrize(
    "intensity",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_intensity(intensity):

    with pytest.raises(ValueError):

        RiskParameters(
            radius_m=300,
            intensity=intensity,
        )


@pytest.mark.parametrize(
    "distance",
    [
        -1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_distance(
    parameters,
    distance,
):

    with pytest.raises(ValueError):

        calculate_spatial_risk(
            distance,
            parameters,
        )


def test_zero_intensity():

    parameters = RiskParameters(
        radius_m=300,
        intensity=0.0,
    )

    for distance in range(0, 601, 10):

        assert calculate_spatial_risk(
            distance,
            parameters,
        ) == 0.0


def test_partial_intensity():

    parameters = RiskParameters(
        radius_m=300,
        intensity=0.6,
    )

    assert calculate_spatial_risk(
        0,
        parameters,
    ) == pytest.approx(0.6)

    assert calculate_spatial_risk(
        150,
        parameters,
    ) == pytest.approx(0.3)


def test_risk_is_bounded():

    for intensity in [
        0.0, 0.2, 0.5, 0.8, 1.0
    ]:

        parameters = RiskParameters(
            radius_m=300,
            intensity=intensity,
        )

        for distance in range(0, 1001):

            risk = calculate_spatial_risk(
                distance,
                parameters,
            )

            assert 0 <= risk <= 1

            assert risk <= intensity


def test_monotonic_distance(parameters):

    previous = 1.0

    for distance in range(0, 601):

        current = calculate_spatial_risk(
            distance,
            parameters,
        )

        assert current <= previous

        previous = current


def test_radius_increase():

    small = RiskParameters(
        radius_m=200,
        intensity=1.0,
    )

    large = RiskParameters(
        radius_m=400,
        intensity=1.0,
    )

    first = calculate_spatial_risk(
        100,
        small,
    )

    second = calculate_spatial_risk(
        100,
        large,
    )

    assert first == pytest.approx(0.5)
    assert second == pytest.approx(0.75)

    assert second >= first


def test_invalid_parameter_type():

    with pytest.raises(TypeError):

        calculate_spatial_risk(
            100,
            None,
        )


@pytest.mark.parametrize(
    "risks, expected",
    [
        ([], 0.0),
        ([0.0], 0.0),
        ([0.2, 0.6, 0.4], 0.6),
        ([0.1, 0.9, 0.3], 0.9),
        ([1.0, 0.5], 1.0),
        ([0.0, 0.0, 0.0], 0.0),
    ],
)
def test_combined_risk(risks, expected):

    assert combine_risks(
        risks
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "risk",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
    ],
)
def test_invalid_combined_risk(risk):

    with pytest.raises(ValueError):

        combine_risks(
            [0.2, risk]
        )