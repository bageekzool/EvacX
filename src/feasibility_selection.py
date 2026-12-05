from dataclasses import dataclass

from src.decision_policy import (
    PolicyConfig,
    validate_cost,
)

from src.solution_selection import (
    SelectionPolicy,
    select_solution,
)


@dataclass(frozen=True)
class FeasibilitySelectionResult:

    policy: str

    previous_solution: str | None

    selected_solution: str | None

    optimal_solution: str | None

    previous_cost: float | None

    selected_cost: float | None

    optimal_cost: float | None

    objective_gap: float | None

    relative_gap: float | None

    feasible_candidates: int

    changed: bool

    reason: str


def normalize_candidates(candidates):

    if not isinstance(candidates, dict):

        raise TypeError(
            "Candidates must be a dictionary."
        )

    if not candidates:

        raise ValueError(
            "Candidate collection cannot be empty."
        )

    normalized = {}

    for solution_id, cost in candidates.items():

        if (
            not isinstance(solution_id, str)
            or not solution_id.strip()
        ):

            raise ValueError(
                "Invalid solution identifier."
            )

        normalized[solution_id] = (
            None
            if cost is None
            else validate_cost(cost)
        )

    return normalized


def choose_feasible_solution(
    candidates,
    previous_solution=None,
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

    candidates = normalize_candidates(
        candidates
    )

    if previous_solution is not None:

        if (
            not isinstance(previous_solution, str)
            or not previous_solution.strip()
        ):

            raise ValueError(
                "Invalid previous solution identifier."
            )

    feasible = {
        solution_id: cost

        for solution_id, cost in candidates.items()

        if cost is not None
    }

    previous_cost = candidates.get(
        previous_solution
    )

    if not feasible:

        return FeasibilitySelectionResult(
            policy=policy.value,
            previous_solution=previous_solution,
            selected_solution=None,
            optimal_solution=None,
            previous_cost=previous_cost,
            selected_cost=None,
            optimal_cost=None,
            objective_gap=None,
            relative_gap=None,
            feasible_candidates=0,
            changed=previous_solution is not None,
            reason="no_feasible_solution",
        )

    optimal_solution = min(
        feasible,
        key=lambda solution_id: (
            feasible[solution_id],
            solution_id,
        ),
    )

    optimal_cost = feasible[
        optimal_solution
    ]

    if previous_solution is None:

        selected_solution = optimal_solution

        reason = "initial_selection"

    elif previous_solution not in feasible:

        selected_solution = optimal_solution

        reason = "previous_solution_unavailable"

    else:

        decision = select_solution(
            previous_cost=previous_cost,

            candidate_cost=optimal_cost,

            policy=policy,

            config=config,
        )

        selected_solution = (
            optimal_solution
            if decision.changed
            else previous_solution
        )

        reason = decision.reason

    selected_cost = feasible[
        selected_solution
    ]

    objective_gap = max(
        0.0,
        selected_cost - optimal_cost,
    )

    if optimal_cost > 0:

        relative_gap = (
            objective_gap / optimal_cost
        )

    elif selected_cost == 0:

        relative_gap = 0.0

    else:

        relative_gap = None

    return FeasibilitySelectionResult(
        policy=policy.value,

        previous_solution=previous_solution,

        selected_solution=selected_solution,

        optimal_solution=optimal_solution,

        previous_cost=previous_cost,

        selected_cost=selected_cost,

        optimal_cost=optimal_cost,

        objective_gap=objective_gap,

        relative_gap=relative_gap,

        feasible_candidates=len(feasible),

        changed=(
            previous_solution is not None
            and selected_solution != previous_solution
        ),

        reason=reason,
    )