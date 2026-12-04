import math
from dataclasses import dataclass


def validate_cost(value):

    value = float(value)

    if not math.isfinite(value) or value < 0:
        raise ValueError(
            "Cost must be finite and nonnegative."
        )

    return value


@dataclass(frozen=True)
class PolicyConfig:

    improvement_threshold: float = 0.05

    def __post_init__(self):

        threshold = float(
            self.improvement_threshold
        )

        if not math.isfinite(threshold):
            raise ValueError(
                "Threshold must be finite."
            )

        if not 0 <= threshold <= 1:
            raise ValueError(
                "Threshold must be in [0, 1]."
            )

        object.__setattr__(
            self,
            "improvement_threshold",
            threshold,
        )


@dataclass(frozen=True)
class ImprovementEvaluation:

    previous_cost: float

    candidate_cost: float

    absolute_improvement: float

    relative_improvement: float | None

    strictly_better: bool

    meets_threshold: bool


def evaluate_improvement(
    previous_cost,
    candidate_cost,
    config,
):

    if not isinstance(config, PolicyConfig):
        raise TypeError(
            "Expected PolicyConfig."
        )

    previous = validate_cost(previous_cost)

    candidate = validate_cost(candidate_cost)

    absolute = previous - candidate

    strictly_better = (
        candidate < previous
        and not math.isclose(
            candidate,
            previous,
            rel_tol=1e-9,
            abs_tol=1e-12,
        )
    )

    if previous == 0:

        relative = (
            0.0 if candidate == 0
            else None
        )

    else:

        relative = absolute / previous

    meets_threshold = (
        strictly_better
        and relative is not None
        and (
            relative >= config.improvement_threshold
            or math.isclose(
                relative,
                config.improvement_threshold,
                rel_tol=1e-9,
                abs_tol=1e-12,
            )
        )
    )

    return ImprovementEvaluation(
        previous_cost=previous,
        candidate_cost=candidate,
        absolute_improvement=absolute,
        relative_improvement=relative,
        strictly_better=strictly_better,
        meets_threshold=meets_threshold,
    )


def main():

    config = PolicyConfig(
        improvement_threshold=0.05
    )

    examples = [
        (10.0, 9.7),
        (10.0, 9.5),
        (10.0, 9.0),
        (10.0, 10.0),
        (10.0, 12.0),
        (0.0, 0.0),
        (0.0, 1.0),
    ]

    print("=" * 65)
    print("ABSTRACT OPTIMIZATION IMPROVEMENT POLICY")
    print("=" * 65)

    print(
        "Improvement threshold:",
        config.improvement_threshold,
    )

    for previous, candidate in examples:

        result = evaluate_improvement(
            previous,
            candidate,
            config,
        )

        relative = (
            "Undefined"
            if result.relative_improvement is None
            else f"{result.relative_improvement:.2%}"
        )

        print(
            f"Previous={previous:5.2f} | "
            f"Candidate={candidate:5.2f} | "
            f"Improvement={relative:>10} | "
            f"Threshold met={result.meets_threshold}"
        )

    print("\nImprovement policy demo: PASSED")


if __name__ == "__main__":
    main()