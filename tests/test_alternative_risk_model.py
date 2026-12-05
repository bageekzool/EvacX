import math

import pytest

from src.alternative_risk_model import (
    PowerRiskParameters,
    calculate_power_risk,
)

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
)


@pytest.mark.parametrize(
    "shape",
    [0.5, 1.0, 2.0, 3.0],
)
@pytest.mark.parametrize(
    "intensity",
    [0.0, 0.4, 1.0],
)
def test_center_value(shape, intensity):

    parameters = PowerRiskParameters(
        radius_m=300,
        intensity=intensity,
        shape=shape,
    )

    assert calculate_power_risk(
        0,
        parameters,
    ) == pytest.approx(intensity)


@pytest.mark.parametrize(
    "shape",
    [0.5, 1.0, 2.0, 3.0],
)
@pytest.mark.parametrize(
    "distance",
    [300, 400, 1000],
)
def test_outside_radius(shape, distance):

    parameters = PowerRiskParameters(
        radius_m=300,
        shape=shape,
    )

    assert calculate_power_risk(
        distance,
        parameters,
    ) == 0.0


@pytest.mark.parametrize(
    "distance",
    [0, 30, 60, 100, 150, 240, 300, 400],
)
@pytest.mark.parametrize(
    "intensity",
    [0.0, 0.5, 1.0],
)
def test_linear_equivalence(
    distance,
    intensity,
):

    original = RiskParameters(
        radius_m=300,
        intensity=intensity,
    )

    alternative = PowerRiskParameters(
        radius_m=300,
        intensity=intensity,
        shape=1.0,
    )

    expected = calculate_spatial_risk(
        distance,
        original,
    )

    actual = calculate_power_risk(
        distance,
        alternative,
    )

    assert actual == pytest.approx(
        expected
    )


@pytest.mark.parametrize(
    "shape",
    [0.5, 1.0, 2.0, 3.0, 4.0],
)
def test_monotonicity(shape):

    parameters = PowerRiskParameters(
        radius_m=300,
        intensity=0.8,
        shape=shape,
    )

    values = [
        calculate_power_risk(
            distance,
            parameters,
        )

        for distance in range(401)
    ]

    assert all(
        math.isfinite(value)
        for value in values
    )

    assert all(
        0 <= value <= 1
        for value in values
    )

    assert all(
        first >= second

        for first, second in zip(
            values,
            values[1:],
        )
    )


@pytest.mark.parametrize(
    "shape,expected",
    [
        (0.5, math.sqrt(0.5)),
        (1.0, 0.5),
        (2.0, 0.25),
        (3.0, 0.125),
    ],
)
def test_known_values(
    shape,
    expected,
):

    parameters = PowerRiskParameters(
        radius_m=300,
        intensity=1.0,
        shape=shape,
    )

    assert calculate_power_risk(
        150,
        parameters,
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "radius",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_radius(radius):

    with pytest.raises(ValueError):

        PowerRiskParameters(
            radius_m=radius,
        )


@pytest.mark.parametrize(
    "shape",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_shape(shape):

    with pytest.raises(ValueError):

        PowerRiskParameters(
            radius_m=300,
            shape=shape,
        )


@pytest.mark.parametrize(
    "intensity",
    [-0.1, 1.1, float("nan"), float("inf")],
)
def test_invalid_intensity(intensity):

    with pytest.raises(ValueError):

        PowerRiskParameters(
            radius_m=300,
            intensity=intensity,
        )


@pytest.mark.parametrize(
    "distance",
    [-1, float("nan"), float("inf")],
)
def test_invalid_distance(distance):

    parameters = PowerRiskParameters(
        radius_m=300,
    )

    with pytest.raises(ValueError):

        calculate_power_risk(
            distance,
            parameters,
        )


def test_invalid_parameter_type():

    with pytest.raises(TypeError):

        calculate_power_risk(
            100,
            None,
        )


def test_parameters_are_immutable():

    parameters = PowerRiskParameters(
        radius_m=300,
    )

    with pytest.raises(AttributeError):

        parameters.shape = 3.0