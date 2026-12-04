import math
import random

from dataclasses import dataclass
from enum import Enum


class CostPattern(str, Enum):

    STABLE = "stable"

    GRADUAL = "gradual"

    FLUCTUATING = "fluctuating"

    ABRUPT = "abrupt"


@dataclass(frozen=True)
class GeneratorConfig:

    number_of_steps: int = 50

    number_of_solutions: int = 5

    seed: int = 42

    minimum_cost: float = 1.0

    maximum_cost: float = 100.0

    def __post_init__(self):

        if type(self.number_of_steps) is not int:
            raise TypeError(
                "Number of steps must be an integer."
            )

        if self.number_of_steps < 2:
            raise ValueError(
                "At least two steps are required."
            )

        if type(self.number_of_solutions) is not int:
            raise TypeError(
                "Number of solutions must be an integer."
            )

        if self.number_of_solutions < 2:
            raise ValueError(
                "At least two solutions are required."
            )

        if type(self.seed) is not int:
            raise TypeError(
                "Seed must be an integer."
            )

        minimum = float(self.minimum_cost)

        maximum = float(self.maximum_cost)

        if not math.isfinite(minimum):
            raise ValueError(
                "Minimum cost must be finite."
            )

        if not math.isfinite(maximum):
            raise ValueError(
                "Maximum cost must be finite."
            )

        if minimum <= 0:
            raise ValueError(
                "Minimum cost must be positive."
            )

        if maximum <= minimum:
            raise ValueError(
                "Maximum cost must exceed minimum cost."
            )

        object.__setattr__(
            self,
            "minimum_cost",
            minimum,
        )

        object.__setattr__(
            self,
            "maximum_cost",
            maximum,
        )


def clamp_cost(value, config):

    return min(
        config.maximum_cost,
        max(
            config.minimum_cost,
            value,
        ),
    )


def generate_cost_frames(
    pattern,
    config=None,
):

    if config is None:
        config = GeneratorConfig()

    if not isinstance(config, GeneratorConfig):
        raise TypeError(
            "Expected GeneratorConfig."
        )

    pattern = CostPattern(pattern)

    rng = random.Random(config.seed)

    solution_ids = [
        f"S{i:02d}"
        for i in range(
            config.number_of_solutions
        )
    ]

    cost_range = (
        config.maximum_cost
        - config.minimum_cost
    )

    base = {
        solution_id: (
            config.minimum_cost
            + cost_range
            * rng.uniform(0.3, 0.7)
        )
        for solution_id in solution_ids
    }

    current = base.copy()

    slopes = {
        solution_id: (
            rng.uniform(-0.8, 0.8)
            * cost_range
            / (config.number_of_steps - 1)
        )
        for solution_id in solution_ids
    }

    frames = []

    for step in range(
        config.number_of_steps
    ):

        if step > 0:

            for solution_id in solution_ids:

                previous = current[solution_id]

                if pattern == CostPattern.STABLE:

                    value = (
                        base[solution_id]
                        + rng.gauss(
                            0,
                            cost_range * 0.015,
                        )
                    )

                elif pattern == CostPattern.GRADUAL:

                    value = (
                        base[solution_id]
                        + slopes[solution_id] * step
                        + rng.gauss(
                            0,
                            cost_range * 0.005,
                        )
                    )

                elif pattern == CostPattern.FLUCTUATING:

                    value = (
                        previous
                        + rng.gauss(
                            0,
                            cost_range * 0.08,
                        )
                    )

                else:

                    if rng.random() < 0.12:

                        value = (
                            previous
                            + rng.uniform(
                                -0.3,
                                0.3,
                            ) * cost_range
                        )

                    else:

                        value = (
                            previous
                            + rng.gauss(
                                0,
                                cost_range * 0.003,
                            )
                        )

                current[solution_id] = (
                    clamp_cost(
                        value,
                        config,
                    )
                )

        frames.append(
            current.copy()
        )

    return frames


def summarize_frames(frames):

    values = [
        value
        for frame in frames
        for value in frame.values()
    ]

    if not values:
        raise ValueError(
            "No cost values available."
        )

    changes = []

    for previous, current in zip(
        frames,
        frames[1:],
    ):

        for solution_id in current:

            changes.append(
                abs(
                    current[solution_id]
                    - previous[solution_id]
                )
            )

    return {
        "number_of_steps": len(frames),

        "number_of_solutions": len(
            frames[0]
        ),

        "total_cost_values": len(values),

        "minimum_cost": min(values),

        "maximum_cost": max(values),

        "mean_cost": (
            math.fsum(values)
            / len(values)
        ),

        "mean_absolute_temporal_change": (
            math.fsum(changes)
            / len(changes)
            if changes else 0.0
        ),

        "maximum_absolute_temporal_change": (
            max(changes)
            if changes else 0.0
        ),
    }


def main():

    import json

    config = GeneratorConfig(
        number_of_steps=50,
        number_of_solutions=5,
        seed=42,
    )

    print("=" * 70)
    print("SYNTHETIC OPTIMIZATION COST GENERATOR")
    print("=" * 70)

    total_frames = 0
    total_values = 0

    for pattern in CostPattern:

        frames = generate_cost_frames(
            pattern,
            config,
        )

        summary = summarize_frames(
            frames
        )

        total_frames += len(frames)

        total_values += summary[
            "total_cost_values"
        ]

        print("\nPATTERN:", pattern.value)

        print(
            json.dumps(
                summary,
                indent=4,
            )
        )

        assert len(frames) == 50

        assert all(
            len(frame) == 5
            for frame in frames
        )

        assert all(
            1.0 <= value <= 100.0
            for frame in frames
            for value in frame.values()
        )

    print("\nTotal frames:", total_frames)

    print("Total cost values:", total_values)

    print(
        "\nSynthetic cost generator: PASSED"
    )


if __name__ == "__main__":
    main()