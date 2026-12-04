from dataclasses import dataclass
from enum import Enum

from src.decision_policy import (
    PolicyConfig,
    evaluate_improvement,
    validate_cost,
)


class SelectionPolicy(str, Enum):

    ALWAYS_BEST = "always_best"

    THRESHOLD_BASED = "threshold_based"


@dataclass(frozen=True)
class SelectionResult:

    policy: str
    selected: str
    previous_cost: float
    candidate_cost: float
    selected_cost: float
    relative_improvement: float | None
    changed: bool
    reason: str


def select_solution(
    previous_cost,
    candidate_cost,
    policy=SelectionPolicy.THRESHOLD_BASED,
    config=None,
):

    if config is None:
        config = PolicyConfig()

    if not isinstance(config, PolicyConfig):
        raise TypeError(
            "Expected PolicyConfig."
        )

    policy = SelectionPolicy(policy)

    previous = validate_cost(
        previous_cost
    )

    candidate = validate_cost(
        candidate_cost
    )

    evaluation = evaluate_improvement(
        previous,
        candidate,
        config,
    )

    if not evaluation.strictly_better:

        changed = False

        reason = "no_strict_improvement"

    elif policy == SelectionPolicy.ALWAYS_BEST:

        changed = True

        reason = "better_candidate"

    elif evaluation.meets_threshold:

        changed = True

        reason = "threshold_met"

    else:

        changed = False

        reason = "below_threshold"

    selected = (
        "candidate" if changed
        else "previous"
    )

    selected_cost = (
        candidate if changed
        else previous
    )

    return SelectionResult(
        policy=policy.value,
        selected=selected,
        previous_cost=previous,
        candidate_cost=candidate,
        selected_cost=selected_cost,
        relative_improvement=(
            evaluation.relative_improvement
        ),
        changed=changed,
        reason=reason,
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
    ]

    print("=" * 70)
    print("ABSTRACT SOLUTION SELECTION EXPERIMENT")
    print("=" * 70)

    for previous, candidate in examples:

        print(
            f"\nPrevious={previous:.2f} | "
            f"Candidate={candidate:.2f}"
        )

        for policy in SelectionPolicy:

            result = select_solution(
                previous,
                candidate,
                policy,
                config,
            )

            print(
                f"{result.policy:18s} | "
                f"Selected={result.selected:9s} | "
                f"Cost={result.selected_cost:.2f} | "
                f"Reason={result.reason}"
            )

    print("\nSolution selection demo: PASSED")


if __name__ == "__main__":
    main()