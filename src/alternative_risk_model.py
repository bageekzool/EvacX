import math

from dataclasses import dataclass

from src.risk_model import (
    validate_nonnegative,
    validate_unit_interval,
)


@dataclass(frozen=True)
class PowerRiskParameters:

    radius_m: float

    intensity: float = 1.0

    shape: float = 2.0

    def __post_init__(self):

        radius = float(self.radius_m)

        intensity = validate_unit_interval(
            self.intensity,
            "Intensity",
        )

        shape = float(self.shape)

        if not math.isfinite(radius) or radius <= 0:

            raise ValueError(
                "Radius must be finite and positive."
            )

        if not math.isfinite(shape) or shape <= 0:

            raise ValueError(
                "Shape must be finite and positive."
            )

        object.__setattr__(
            self,
            "radius_m",
            radius,
        )

        object.__setattr__(
            self,
            "intensity",
            intensity,
        )

        object.__setattr__(
            self,
            "shape",
            shape,
        )


def calculate_power_risk(
    distance_m,
    parameters,
):

    if not isinstance(
        parameters,
        PowerRiskParameters,
    ):

        raise TypeError(
            "Expected PowerRiskParameters."
        )

    distance = validate_nonnegative(
        distance_m,
        "Distance",
    )

    if distance >= parameters.radius_m:

        return 0.0

    normalized = max(
        0.0,
        1.0 - distance / parameters.radius_m,
    )

    risk = (
        parameters.intensity
        * normalized ** parameters.shape
    )

    return min(
        1.0,
        max(0.0, risk),
    )


def main():

    print("=" * 70)

    print("M3.1.1 - ALTERNATIVE SYNTHETIC RISK MODEL")

    print("=" * 70)

    distances = [
        0,
        50,
        100,
        150,
        200,
        250,
        300,
        400,
    ]

    shapes = [
        0.5,
        1.0,
        2.0,
        3.0,
    ]

    print(
        f"{'Distance':>10}"
        + "".join(
            f"{'p=' + str(p):>12}"
            for p in shapes
        )
    )

    print("-" * 70)

    for distance in distances:

        values = []

        for shape in shapes:

            parameters = PowerRiskParameters(
                radius_m=300.0,
                intensity=1.0,
                shape=shape,
            )

            risk = calculate_power_risk(
                distance,
                parameters,
            )

            assert math.isfinite(risk)

            assert 0.0 <= risk <= 1.0

            values.append(risk)

        print(
            f"{distance:>10}"
            + "".join(
                f"{value:>12.6f}"
                for value in values
            )
        )

    print("-" * 70)

    print("Synthetic risk model demo: PASSED")


if __name__ == "__main__":

    main()