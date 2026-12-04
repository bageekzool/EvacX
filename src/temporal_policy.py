import math
from dataclasses import dataclass, asdict

from src.decision_policy import (
    PolicyConfig,
    validate_cost,
)

from src.solution_selection import (
    SelectionPolicy,
    select_solution,
)


@dataclass(frozen=True)
class TemporalSelectionRecord:

    step: int
    policy: str
    previous_solution: str | None
    selected_solution: str
    best_solution: str
    selected_cost: float
    optimal_cost: float
    objective_gap: float
    relative_gap: float | None
    changed: bool
    reason: str

    def to_dict(self):

        return asdict(self)


def normalize_frames(frames):

    frames = tuple(frames)

    if not frames:
        raise ValueError(
            "Frames cannot be empty."
        )

    normalized = []

    expected_ids = None

    for frame in frames:

        if not isinstance(frame, dict):
            raise TypeError(
                "Each frame must be a dictionary."
            )

        if not frame:
            raise ValueError(
                "A frame cannot be empty."
            )

        current = {}

        for solution_id, cost in frame.items():

            if not isinstance(solution_id, str):
                raise ValueError(
                    "Solution ID must be a string."
                )

            if not solution_id.strip():
                raise ValueError(
                    "Solution ID cannot be empty."
                )

            current[solution_id] = (
                validate_cost(cost)
            )

        current_ids = set(current)

        if expected_ids is None:

            expected_ids = current_ids

        elif current_ids != expected_ids:

            raise ValueError(
                "All frames must contain "
                "the same solution IDs."
            )

        normalized.append(current)

    return tuple(normalized)


def evaluate_temporal_policy(
    frames,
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

    frames = normalize_frames(frames)

    records = []

    previous = None

    for step, frame in enumerate(frames):

        best = min(
            frame,
            key=lambda solution_id: (
                frame[solution_id],
                solution_id,
            ),
        )

        optimal_cost = frame[best]

        if previous is None:

            selected = best

            changed = False

            reason = "initial_selection"

        else:

            decision = select_solution(
                previous_cost=frame[previous],
                candidate_cost=optimal_cost,
                policy=policy,
                config=config,
            )

            selected = (
                best
                if decision.changed
                else previous
            )

            changed = selected != previous

            reason = decision.reason

        selected_cost = frame[selected]

        objective_gap = max(
            0.0,
            selected_cost - optimal_cost,
        )

        if optimal_cost == 0:

            relative_gap = (
                0.0
                if selected_cost == 0
                else None
            )

        else:

            relative_gap = (
                objective_gap / optimal_cost
            )

        record = TemporalSelectionRecord(
            step=step,
            policy=policy.value,
            previous_solution=previous,
            selected_solution=selected,
            best_solution=best,
            selected_cost=selected_cost,
            optimal_cost=optimal_cost,
            objective_gap=objective_gap,
            relative_gap=relative_gap,
            changed=changed,
            reason=reason,
        )

        records.append(record)

        previous = selected

    return records


def summarize_temporal_records(records):

    records = tuple(records)

    if not records:

        raise ValueError(
            "Records cannot be empty."
        )

    policies = {
        record.policy
        for record in records
    }

    if len(policies) != 1:

        raise ValueError(
            "Records must use one policy."
        )

    selected_sum = math.fsum(
        record.selected_cost
        for record in records
    )

    optimal_sum = math.fsum(
        record.optimal_cost
        for record in records
    )

    gap_sum = math.fsum(
        record.objective_gap
        for record in records
    )

    changes = sum(
        record.changed
        for record in records
    )

    transitions = len(records) - 1

    return {
        "policy": records[0].policy,

        "total_steps": len(records),

        "transitions": transitions,

        "solution_changes": changes,

        "change_rate_percent": (
            100 * changes / transitions
            if transitions else 0.0
        ),

        "total_selected_cost":
            selected_sum,

        "total_optimal_cost":
            optimal_sum,

        "total_objective_gap":
            gap_sum,

        "mean_objective_gap":
            gap_sum / len(records),

        "maximum_objective_gap": max(
            record.objective_gap
            for record in records
        ),

        "relative_total_gap_percent": (
            100 * gap_sum / optimal_sum
            if optimal_sum > 0
            else (
                0.0 if gap_sum == 0
                else None
            )
        ),
    }