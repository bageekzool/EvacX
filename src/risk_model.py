import math
from dataclasses import dataclass


def validate_nonnegative(value, name):
    value = float(value)

    if not math.isfinite(value) or value < 0:
        raise ValueError(
            f"{name} must be finite and nonnegative."
        )

    return value


def validate_unit_interval(value, name):
    value = float(value)

    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(
            f"{name} must be in [0, 1]."
        )

    return value


@dataclass(frozen=True)
class RiskParameters:

    radius_m: float
    intensity: float = 1.0

    def __post_init__(self):

        radius = validate_nonnegative(
            self.radius_m,
            "Radius",
        )

        if radius == 0:
            raise ValueError(
                "Radius must be positive."
            )

        intensity = validate_unit_interval(
            self.intensity,
            "Intensity",
        )

        object.__setattr__(
            self, "radius_m", radius
        )

        object.__setattr__(
            self, "intensity", intensity
        )


def calculate_spatial_risk(
    distance_m,
    parameters,
):

    distance = validate_nonnegative(
        distance_m,
        "Distance",
    )

    if not isinstance(
        parameters,
        RiskParameters,
    ):
        raise TypeError(
            "Expected RiskParameters."
        )

    normalized_distance = (
        distance / parameters.radius_m
    )

    spatial_factor = max(
        0.0,
        1.0 - normalized_distance,
    )

    risk = (
        parameters.intensity
        * spatial_factor
    )

    return min(
        1.0,
        max(0.0, risk),
    )


def combine_risks(risks):

    combined = 0.0

    for risk in risks:

        risk = validate_unit_interval(
            risk,
            "Risk",
        )

        combined = max(
            combined,
            risk,
        )

    return combined


def main():

    parameters = RiskParameters(
        radius_m=300.0,
        intensity=1.0,
    )

    distances = [
        0,
        30,
        60,
        150,
        240,
        300,
        400,
    ]

    print("=" * 60)
    print("SYNTHETIC SPATIAL RISK MODEL")
    print("=" * 60)

    print(
        f"Radius: {parameters.radius_m:.1f} m"
    )

    print(
        f"Intensity: {parameters.intensity:.2f}"
    )

    print("\nDistance (m) | Synthetic risk")
    print("-" * 40)

    for distance in distances:

        risk = calculate_spatial_risk(
            distance,
            parameters,
        )

        print(
            f"{distance:12.1f} | "
            f"{risk:.6f}"
        )

    combined = combine_risks(
        [0.2, 0.6, 0.4]
    )

    print(
        "\nCombined risk example:",
        combined,
    )

    print("\nRisk model demonstration: PASSED")


if __name__ == "__main__":
    main()