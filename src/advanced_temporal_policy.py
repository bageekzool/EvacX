import math

from dataclasses import dataclass, asdict

from src.decision_policy import PolicyConfig

from src.solution_selection import SelectionPolicy

from src.feasibility_selection import (
    normalize_candidates,
    choose_feasible_solution,
)


@dataclass(frozen=True)
class AdvancedTemporalRecord:

    step: int
    policy: str
    previous_solution: str | None
    selected_solution: str | None
    optimal_solution: str | None

    selected_cost: float | None
    optimal_cost: float | None
    objective_gap: float | None
    relative_gap: float | None

    feasible_candidates: int
    event: str
    reason: str
    changed: bool

    def to_dict(self):

        return asdict(self)


def normalize_temporal_frames(frames):

    normalized = tuple(
        normalize_candidates(frame)
        for frame in frames
    )

    if not normalized:

        raise ValueError(
            "At least one temporal frame is required."
        )

    return normalized


def classify_event(step, previous, selected, reason):

    if step == 0:

        return (
            "initial_selection"
            if selected is not None
            else "unavailable"
        )

    if previous is None and selected is None:

        return "unavailable"

    if previous is not None and selected is None:

        return "solution_loss"

    if previous is None and selected is not None:

        return "solution_recovery"

    if previous == selected:

        return "retained"

    if reason == "previous_solution_unavailable":

        return "forced_switch"

    return "voluntary_switch"


def evaluate_advanced_temporal_policy(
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

    frames = normalize_temporal_frames(frames)

    records = []

    previous = None

    for step, frame in enumerate(frames):

        result = choose_feasible_solution(
            candidates=frame,
            previous_solution=previous,
            policy=policy,
            config=config,
        )

        selected = result.selected_solution

        event = classify_event(
            step,
            previous,
            selected,
            result.reason,
        )

        record = AdvancedTemporalRecord(
            step=step,
            policy=policy.value,
            previous_solution=previous,
            selected_solution=selected,
            optimal_solution=result.optimal_solution,
            selected_cost=result.selected_cost,
            optimal_cost=result.optimal_cost,
            objective_gap=result.objective_gap,
            relative_gap=result.relative_gap,
            feasible_candidates=result.feasible_candidates,
            event=event,
            reason=result.reason,
            changed=(
                step > 0
                and previous != selected
            ),
        )

        records.append(record)

        previous = selected

    return records


def summarize_advanced_records(records):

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
            "Records must use the same policy."
        )

    if [r.step for r in records] != list(
        range(len(records))
    ):

        raise ValueError(
            "Invalid temporal record sequence."
        )

    available = [
        record
        for record in records
        if record.selected_solution is not None
    ]

    event_counts = {
        event: 0

        for event in (
            "initial_selection",
            "retained",
            "voluntary_switch",
            "forced_switch",
            "solution_loss",
            "solution_recovery",
            "unavailable",
        )
    }

    for record in records:

        event_counts[record.event] += 1

    selected_total = math.fsum(
        record.selected_cost
        for record in available
    )

    optimal_total = math.fsum(
        record.optimal_cost
        for record in available
    )

    gap_total = math.fsum(
        record.objective_gap
        for record in available
    )

    relative_gap = (
        100.0 * gap_total / optimal_total
        if optimal_total > 0
        else (
            0.0
            if available and gap_total == 0
            else None
        )
    )

    total_switches = (
        event_counts["voluntary_switch"]
        + event_counts["forced_switch"]
    )

    transitions = len(records) - 1

    comparable_transitions = sum(
        first.selected_solution is not None
        and second.selected_solution is not None

        for first, second in zip(
            records,
            records[1:],
        )
    )

    return {
        "policy": records[0].policy,

        "total_steps": len(records),

        "transitions": transitions,

        "available_steps": len(available),

        "unavailable_steps":
            len(records) - len(available),

        "availability_percent":
            100.0 * len(available) / len(records),

        "total_switches": total_switches,

        "voluntary_switches":
            event_counts["voluntary_switch"],

        "forced_switches":
            event_counts["forced_switch"],

        "solution_losses":
            event_counts["solution_loss"],

        "solution_recoveries":
            event_counts["solution_recovery"],

        "retained_steps":
            event_counts["retained"],

        "comparable_transitions":
            comparable_transitions,

        "switch_rate_percent": (
            100.0
            * total_switches
            / comparable_transitions

            if comparable_transitions > 0
            else None
        ),

        "state_changes": sum(
            record.changed
            for record in records
        ),

        "total_selected_cost": (
            selected_total
            if available
            else None
        ),

        "total_optimal_cost": (
            optimal_total
            if available
            else None
        ),

        "total_objective_gap": (
            gap_total
            if available
            else None
        ),

        "mean_objective_gap": (
            gap_total / len(available)
            if available
            else None
        ),

        "maximum_objective_gap": max(
            (
                record.objective_gap
                for record in available
            ),
            default=None,
        ),

        "relative_total_gap_percent":
            relative_gap,

        "event_counts": event_counts,
    }