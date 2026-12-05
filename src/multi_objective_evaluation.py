import math
from dataclasses import dataclass

from src.weight_analysis import (
    WeightCombination,
    calculate_weighted_objective,
    validate_nonnegative,
)


TOL = 1e-10


@dataclass(frozen=True)
class ObjectiveCandidate:

    solution_id: str
    distance_value: float
    risk_value: float

    def __post_init__(self):

        if (
            not isinstance(self.solution_id, str)
            or not self.solution_id.strip()
        ):
            raise ValueError("Invalid solution ID.")

        distance = validate_nonnegative(
            self.distance_value,
            "Distance value",
        )

        risk = validate_nonnegative(
            self.risk_value,
            "Risk value",
        )

        object.__setattr__(
            self, "distance_value", distance
        )

        object.__setattr__(
            self, "risk_value", risk
        )


def normalize_candidates(candidates):

    candidates = tuple(candidates)

    if not candidates:
        raise ValueError("Candidates cannot be empty.")

    if not all(
        isinstance(item, ObjectiveCandidate)
        for item in candidates
    ):
        raise TypeError("Invalid candidate type.")

    identifiers = [
        item.solution_id for item in candidates
    ]

    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate solution IDs.")

    return candidates


def dominates(first, second):

    no_worse = (
        first.distance_value <= second.distance_value
        and first.risk_value <= second.risk_value
    )

    strictly_better = (
        first.distance_value < second.distance_value
        or first.risk_value < second.risk_value
    )

    return no_worse and strictly_better


def find_pareto_front(candidates):

    candidates = normalize_candidates(candidates)

    return tuple(
        sorted(
            (
                current
                for current in candidates
                if not any(
                    dominates(other, current)
                    for other in candidates
                    if other.solution_id
                    != current.solution_id
                )
            ),
            key=lambda item: (
                item.distance_value,
                item.risk_value,
                item.solution_id,
            ),
        )
    )


@dataclass(frozen=True)
class WeightedEvaluationResult:

    weight_id: str
    distance_weight: float
    risk_weight: float

    selected_solution: str
    optimal_solution_ids: tuple[str, ...]

    distance_value: float
    risk_value: float
    objective_value: float

    pareto_efficient: bool
    number_of_candidates: int

    def to_dict(self):

        return {
            "weight_id": self.weight_id,
            "distance_weight": self.distance_weight,
            "risk_weight": self.risk_weight,
            "selected_solution": self.selected_solution,

            "optimal_solution_ids":
                ";".join(self.optimal_solution_ids),

            "distance_value": self.distance_value,
            "risk_value": self.risk_value,
            "objective_value": self.objective_value,
            "pareto_efficient": self.pareto_efficient,

            "number_of_candidates":
                self.number_of_candidates,
        }


def evaluate_weighted_candidates(candidates, weights):

    candidates = normalize_candidates(candidates)

    if not isinstance(weights, WeightCombination):
        raise TypeError("Expected WeightCombination.")

    costs = {
        item.solution_id: calculate_weighted_objective(
            item.distance_value,
            item.risk_value,
            weights,
        )
        for item in candidates
    }

    minimum = min(costs.values())

    optimal_ids = tuple(
        sorted(
            solution_id
            for solution_id, cost in costs.items()
            if math.isclose(
                cost,
                minimum,
                rel_tol=0.0,
                abs_tol=TOL,
            )
        )
    )

    front = find_pareto_front(candidates)

    pareto_ids = {
        item.solution_id for item in front
    }

    optimal_candidates = [
        item
        for item in candidates
        if item.solution_id in optimal_ids
    ]

    selected = min(
        optimal_candidates,
        key=lambda item: (
            item.solution_id not in pareto_ids,
            costs[item.solution_id],
            item.distance_value,
            item.risk_value,
            item.solution_id,
        ),
    )

    return WeightedEvaluationResult(
        weight_id=weights.identifier,
        distance_weight=weights.distance_weight,
        risk_weight=weights.risk_weight,

        selected_solution=selected.solution_id,
        optimal_solution_ids=optimal_ids,

        distance_value=selected.distance_value,
        risk_value=selected.risk_value,

        objective_value=costs[selected.solution_id],

        pareto_efficient=(
            selected.solution_id in pareto_ids
        ),

        number_of_candidates=len(candidates),
    )