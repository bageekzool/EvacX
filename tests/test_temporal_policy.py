import math

import pytest

from src.decision_policy import PolicyConfig

from src.solution_selection import (
    SelectionPolicy,
)

from src.temporal_policy import (
    TemporalSelectionRecord,
    normalize_frames,
    evaluate_temporal_policy,
    summarize_temporal_records,
)


@pytest.fixture
def frames():

    return [
        {"A": 10.0, "B": 12.0, "C": 13.0},
        {"A": 10.0, "B": 9.7, "C": 13.0},
        {"A": 10.0, "B": 9.5, "C": 12.0},
        {"A": 10.0, "B": 9.0, "C": 8.5},
        {"A": 10.0, "B": 9.0, "C": 8.9},
        {"A": 9.0, "B": 8.8, "C": 8.9},
        {"A": 8.0, "B": 9.0, "C": 10.0},
    ]


@pytest.fixture
def config():

    return PolicyConfig(0.05)


@pytest.mark.parametrize(
    "policy",
    list(SelectionPolicy),
)
def test_record_count(frames, policy):

    records = evaluate_temporal_policy(
        frames,
        policy,
    )

    assert len(records) == 7

    assert all(
        isinstance(
            record,
            TemporalSelectionRecord,
        )
        for record in records
    )


def test_step_order(frames):

    records = evaluate_temporal_policy(
        frames
    )

    assert [
        record.step
        for record in records
    ] == list(range(7))


@pytest.mark.parametrize(
    "policy",
    list(SelectionPolicy),
)
def test_initial_selection(
    frames,
    policy,
):

    records = evaluate_temporal_policy(
        frames,
        policy,
    )

    first = records[0]

    assert first.selected_solution == "A"

    assert first.previous_solution is None

    assert first.selected_cost == 10

    assert not first.changed

    assert first.reason == (
        "initial_selection"
    )


def test_always_best_sequence(
    frames,
    config,
):

    records = evaluate_temporal_policy(
        frames,
        SelectionPolicy.ALWAYS_BEST,
        config,
    )

    assert [
        record.selected_solution
        for record in records
    ] == [
        "A", "B", "B", "C", "C", "B", "A"
    ]


def test_threshold_sequence(
    frames,
    config,
):

    records = evaluate_temporal_policy(
        frames,
        SelectionPolicy.THRESHOLD_BASED,
        config,
    )

    assert [
        record.selected_solution
        for record in records
    ] == [
        "A", "A", "B", "C", "C", "C", "A"
    ]


def test_always_best_objective(frames):

    records = evaluate_temporal_policy(
        frames,
        SelectionPolicy.ALWAYS_BEST,
    )

    for record in records:

        assert record.selected_cost == (
            pytest.approx(
                record.optimal_cost
            )
        )

        assert record.objective_gap == (
            pytest.approx(0.0)
        )


def test_threshold_objective(frames):

    records = evaluate_temporal_policy(
        frames,
        SelectionPolicy.THRESHOLD_BASED,
    )

    assert records[1].selected_cost == 10

    assert records[1].optimal_cost == 9.7

    assert records[1].objective_gap == (
        pytest.approx(0.3)
    )


def test_switch_count(frames):

    best = summarize_temporal_records(
        evaluate_temporal_policy(
            frames,
            SelectionPolicy.ALWAYS_BEST,
        )
    )

    threshold = summarize_temporal_records(
        evaluate_temporal_policy(
            frames,
            SelectionPolicy.THRESHOLD_BASED,
        )
    )

    assert best["solution_changes"] == 4

    assert threshold["solution_changes"] == 3


def test_total_costs(frames):

    best = summarize_temporal_records(
        evaluate_temporal_policy(
            frames,
            SelectionPolicy.ALWAYS_BEST,
        )
    )

    threshold = summarize_temporal_records(
        evaluate_temporal_policy(
            frames,
            SelectionPolicy.THRESHOLD_BASED,
        )
    )

    assert best["total_selected_cost"] == (
        pytest.approx(63.4)
    )

    assert threshold["total_selected_cost"] == (
        pytest.approx(63.8)
    )


def test_total_gap(frames):

    summary = summarize_temporal_records(
        evaluate_temporal_policy(frames)
    )

    assert summary["total_objective_gap"] == (
        pytest.approx(0.4)
    )


def test_zero_threshold(frames):

    best = evaluate_temporal_policy(
        frames,
        SelectionPolicy.ALWAYS_BEST,
    )

    threshold = evaluate_temporal_policy(
        frames,
        SelectionPolicy.THRESHOLD_BASED,
        PolicyConfig(0.0),
    )

    assert [
        record.selected_solution
        for record in best
    ] == [
        record.selected_solution
        for record in threshold
    ]


def test_tie_stability():

    frames = [
        {"A": 10, "B": 5},
        {"A": 5, "B": 5},
    ]

    records = evaluate_temporal_policy(
        frames,
        SelectionPolicy.ALWAYS_BEST,
    )

    assert records[0].selected_solution == "B"

    assert records[1].selected_solution == "B"

    assert not records[1].changed


def test_single_frame():

    records = evaluate_temporal_policy(
        [{"A": 5, "B": 10}]
    )

    summary = summarize_temporal_records(
        records
    )

    assert summary["total_steps"] == 1

    assert summary["transitions"] == 0

    assert summary["solution_changes"] == 0

    assert summary["change_rate_percent"] == 0


def test_zero_cost():

    records = evaluate_temporal_policy(
        [
            {"A": 0, "B": 0},
            {"A": 0, "B": 0},
        ]
    )

    summary = summarize_temporal_records(
        records
    )

    assert summary["total_selected_cost"] == 0

    assert summary["relative_total_gap_percent"] == 0


def test_reproducibility(frames):

    first = evaluate_temporal_policy(
        frames
    )

    second = evaluate_temporal_policy(
        frames
    )

    assert first == second


def test_input_unchanged(frames):

    original = [
        frame.copy()
        for frame in frames
    ]

    evaluate_temporal_policy(
        frames
    )

    assert frames == original


def test_to_dict(frames):

    record = evaluate_temporal_policy(
        frames
    )[0]

    result = record.to_dict()

    assert result["step"] == 0

    assert result["selected_solution"] == "A"

    assert result["changed"] is False


def test_empty_frames():

    with pytest.raises(ValueError):

        normalize_frames([])


def test_empty_frame():

    with pytest.raises(ValueError):

        normalize_frames([{}])


def test_invalid_frame_type():

    with pytest.raises(TypeError):

        normalize_frames([[1, 2]])


def test_inconsistent_ids():

    with pytest.raises(ValueError):

        normalize_frames([
            {"A": 1, "B": 2},
            {"A": 1, "C": 2},
        ])


@pytest.mark.parametrize(
    "solution_id",
    ["", " ", 1, None],
)
def test_invalid_solution_id(solution_id):

    with pytest.raises(ValueError):

        normalize_frames([
            {solution_id: 1}
        ])


@pytest.mark.parametrize(
    "cost",
    [-1, math.nan, math.inf, -math.inf],
)
def test_invalid_cost(cost):

    with pytest.raises(ValueError):

        normalize_frames([
            {"A": cost}
        ])


def test_invalid_policy(frames):

    with pytest.raises(ValueError):

        evaluate_temporal_policy(
            frames,
            policy="invalid",
        )


def test_invalid_config(frames):

    with pytest.raises(TypeError):

        evaluate_temporal_policy(
            frames,
            config="invalid",
        )


def test_empty_summary():

    with pytest.raises(ValueError):

        summarize_temporal_records([])


def test_mixed_policy_summary(frames):

    first = evaluate_temporal_policy(
        frames,
        SelectionPolicy.ALWAYS_BEST,
    )

    second = evaluate_temporal_policy(
        frames,
        SelectionPolicy.THRESHOLD_BASED,
    )

    with pytest.raises(ValueError):

        summarize_temporal_records(
            first + second
        )