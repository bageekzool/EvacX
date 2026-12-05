import math
from dataclasses import dataclass


TOLERANCE = 1e-10


def validate_nonnegative(value, name):

    value = float(value)

    if not math.isfinite(value) or value < 0:
        raise ValueError(
            f"{name} must be finite and nonnegative."
        )

    return value


@dataclass(frozen=True)
class WeightCombination:

    distance_weight: float
    risk_weight: float

    def __post_init__(self):

        distance = validate_nonnegative(
            self.distance_weight,
            "Distance weight",
        )

        risk = validate_nonnegative(
            self.risk_weight,
            "Risk weight",
        )

        if distance > 1 or risk > 1:
            raise ValueError(
                "Weights must be between 0 and 1."
            )

        if not math.isclose(
            distance + risk,
            1.0,
            rel_tol=0.0,
            abs_tol=TOLERANCE,
        ):
            raise ValueError(
                "Weights must sum to 1."
            )

        object.__setattr__(
            self, "distance_weight", distance
        )

        object.__setattr__(
            self, "risk_weight", risk
        )

    @property
    def identifier(self):

        return (
            f"d{self.distance_weight:.10g}"
            f"_r{self.risk_weight:.10g}"
        )

    def to_dict(self):

        return {
            "weight_id": self.identifier,
            "distance_weight": self.distance_weight,
            "risk_weight": self.risk_weight,
        }


def generate_weight_combinations(divisions=10):

    if type(divisions) is not int:
        raise TypeError(
            "Divisions must be an integer."
        )

    if divisions <= 0:
        raise ValueError(
            "Divisions must be positive."
        )

    return tuple(
        WeightCombination(
            distance_weight=i / divisions,
            risk_weight=(divisions - i) / divisions,
        )

        for i in range(divisions + 1)
    )


def calculate_weighted_objective(
    distance_value,
    risk_value,
    weights,
):

    if not isinstance(weights, WeightCombination):
        raise TypeError(
            "Expected WeightCombination."
        )

    distance = validate_nonnegative(
        distance_value,
        "Distance value",
    )

    risk = validate_nonnegative(
        risk_value,
        "Risk value",
    )

    return math.fsum((
        weights.distance_weight * distance,
        weights.risk_weight * risk,
    ))