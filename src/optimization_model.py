import json
import math

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CONFIG_PATH = (
    PROJECT_ROOT
    / "configs"
    / "optimization_config.json"
)


@dataclass(frozen=True)
class OptimizationConfig:

    distance_weight: float = 0.4
    risk_weight: float = 0.6
    distance_reference_m: float = 100.0
    maximum_edge_risk: float = 0.8

    def __post_init__(self):

        values = (
            self.distance_weight,
            self.risk_weight,
            self.distance_reference_m,
            self.maximum_edge_risk,
        )

        if not all(math.isfinite(v) for v in values):
            raise ValueError(
                "Configuration must contain finite values."
            )

        if not 0 <= self.distance_weight <= 1:
            raise ValueError("Invalid distance weight.")

        if not 0 <= self.risk_weight <= 1:
            raise ValueError("Invalid risk weight.")

        if not math.isclose(
            self.distance_weight + self.risk_weight,
            1.0,
            rel_tol=1e-9,
        ):
            raise ValueError("Weights must sum to 1.")

        if self.distance_reference_m <= 0:
            raise ValueError(
                "Distance reference must be positive."
            )

        if not 0 <= self.maximum_edge_risk <= 1:
            raise ValueError("Invalid risk threshold.")


def load_optimization_config():

    with CONFIG_PATH.open(
        "r", encoding="utf-8-sig"
    ) as file:
        data = json.load(file)

    return OptimizationConfig(**data)


def normalize_distance(length_m, config):

    length_m = float(length_m)

    if not math.isfinite(length_m) or length_m <= 0:
        raise ValueError("Invalid edge length.")

    return length_m / config.distance_reference_m


def validate_risk(risk):

    risk = float(risk)

    if not math.isfinite(risk):
        raise ValueError("Risk must be finite.")

    if not 0 <= risk <= 1:
        raise ValueError("Risk must be between 0 and 1.")

    return risk


def normalize_risk(length_m, risk, config):

    risk = validate_risk(risk)

    distance = normalize_distance(
        length_m, config
    )

    return risk * distance


def calculate_edge_cost(length_m, risk, config):

    distance_cost = normalize_distance(
        length_m,
        config,
    )

    risk_cost = normalize_risk(
        length_m,
        risk,
        config,
    )

    return (
        config.distance_weight * distance_cost
        + config.risk_weight * risk_cost
    )


def is_edge_feasible(risk, is_open, config):

    risk = validate_risk(risk)

    if not isinstance(is_open, bool):
        raise ValueError(
            "Road availability must be boolean."
        )

    return (
        is_open
        and risk <= config.maximum_edge_risk
    )


def main():

    config = load_optimization_config()

    print("=" * 60)
    print("MATHEMATICAL OPTIMIZATION MODEL")
    print("=" * 60)

    print("Distance weight:", config.distance_weight)
    print("Risk weight:", config.risk_weight)
    print("Reference distance:", config.distance_reference_m)
    print("Maximum edge risk:", config.maximum_edge_risk)

    examples = [
        (100.0, 0.0, True),
        (150.0, 0.5, True),
        (200.0, 0.9, True),
        (100.0, 0.2, False),
    ]

    for length, risk, is_open in examples:

        cost = calculate_edge_cost(
            length, risk, config
        )

        feasible = is_edge_feasible(
            risk, is_open, config
        )

        print("\nEdge example")
        print(f"Length: {length:.2f} m")
        print(f"Risk: {risk:.2f}")
        print(f"Open: {is_open}")
        print(f"Cost: {cost:.4f}")
        print(f"Feasible: {feasible}")

    print("\nModel demonstration: COMPLETED")


if __name__ == "__main__":
    main()