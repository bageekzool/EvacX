import pytest

from src.decision_policy import PolicyConfig

from src.solution_selection import SelectionPolicy

from src.advanced_temporal_policy import (
    normalize_temporal_frames,
    evaluate_advanced_temporal_policy,
    summarize_advanced_records,
)


POLICIES = list(SelectionPolicy)

FRAMES = [
    {"A": 10, "B": 12, "C": 14},
    {"A": 10, "B": 9.7, "C": 13},
    {"A": None, "B": 9, "C": 11},
    {"A": None, "B": None, "C": None},
    {"A": 8, "B": 9, "C": 12},
    {"A": 8, "B": 7.8, "C": 11},
    {"A": 8, "B": 7, "C": 10},
    {"A": 8, "B": 7, "C": 10},
]


def run_policy(policy, frames=FRAMES, threshold=0.05):

    return evaluate_advanced_temporal_policy(
        frames,
        policy=policy,
        config=PolicyConfig(
            improvement_threshold=threshold
        ),
    )


@pytest.mark.parametrize("policy", POLICIES)
def test_record_count(policy):

    records = run_policy(policy)

    assert len(records) == 8

    assert [r.step for r in records] == list(
        range(8)
    )


@pytest.mark.parametrize("policy", POLICIES)
def test_selected_solution_validity(policy):

    records = run_policy(policy)

    for frame, record in zip(FRAMES, records):

        if record.selected_solution is None:

            assert all(
                value is None
                for value in frame.values()
            )

        else:

            assert frame[
                record.selected_solution
            ] is not None

            assert record.selected_cost == frame[
                record.selected_solution
            ]


@pytest.mark.parametrize("policy", POLICIES)
def test_independent_optimal_cost(policy):

    records = run_policy(policy)

    for frame, record in zip(FRAMES, records):

        costs = [
            cost
            for cost in frame.values()
            if cost is not None
        ]

        expected = min(
            costs,
            default=None,
        )

        assert record.optimal_cost == expected


def test_always_best_sequence():

    records = run_policy(
        SelectionPolicy.ALWAYS_BEST
    )

    assert [
        r.selected_solution
        for r in records
    ] == [
        "A", "B", "B", None,
        "A", "B", "B", "B",
    ]


def test_threshold_sequence():

    records = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    assert [
        r.selected_solution
        for r in records
    ] == [
        "A", "A", "B", None,
        "A", "A", "B", "B",
    ]


@pytest.mark.parametrize("policy", POLICIES)
def test_loss_and_recovery(policy):

    records = run_policy(policy)

    assert records[3].event == "solution_loss"

    assert records[3].selected_cost is None

    assert records[3].objective_gap is None

    assert records[4].event == "solution_recovery"


def test_forced_switch():

    records = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    assert records[2].event == "forced_switch"

    assert records[2].selected_solution == "B"

    assert records[2].objective_gap == 0


def test_voluntary_switch():

    records = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    assert records[6].event == "voluntary_switch"


def test_retention():

    records = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    assert records[1].event == "retained"

    assert records[5].event == "retained"


@pytest.mark.parametrize("policy", POLICIES)
def test_unavailable_sequence(policy):

    frames = [
        {"A": None, "B": None},
        {"A": None, "B": None},
        {"A": None, "B": None},
    ]

    records = run_policy(
        policy,
        frames=frames,
    )

    summary = summarize_advanced_records(
        records
    )

    assert summary["available_steps"] == 0

    assert summary["unavailable_steps"] == 3

    assert summary["availability_percent"] == 0

    assert summary["total_switches"] == 0

    assert summary["total_selected_cost"] is None

    assert summary["relative_total_gap_percent"] is None


@pytest.mark.parametrize("policy", POLICIES)
def test_recovery_from_initial_unavailability(policy):

    records = run_policy(
        policy,
        frames=[
            {"A": None},
            {"A": 5},
        ],
    )

    assert records[0].event == "unavailable"

    assert records[1].event == "solution_recovery"


@pytest.mark.parametrize("policy", POLICIES)
def test_changing_candidate_identifiers(policy):

    records = run_policy(
        policy,
        frames=[
            {"A": 10, "B": 12},
            {"C": 8, "D": 9},
        ],
    )

    assert records[0].selected_solution == "A"

    assert records[1].selected_solution == "C"

    assert records[1].event == "forced_switch"


def test_always_best_summary():

    records = run_policy(
        SelectionPolicy.ALWAYS_BEST
    )

    summary = summarize_advanced_records(records)

    assert summary["total_switches"] == 2

    assert summary["voluntary_switches"] == 2

    assert summary["forced_switches"] == 0

    assert summary["state_changes"] == 4

    assert summary["total_selected_cost"] == pytest.approx(
        58.5
    )

    assert summary["total_objective_gap"] == 0


def test_threshold_summary():

    records = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    summary = summarize_advanced_records(records)

    assert summary["total_switches"] == 2

    assert summary["forced_switches"] == 1

    assert summary["voluntary_switches"] == 1

    assert summary["state_changes"] == 4

    assert summary["total_selected_cost"] == pytest.approx(
        59.0
    )

    assert summary["total_optimal_cost"] == pytest.approx(
        58.5
    )

    assert summary["total_objective_gap"] == pytest.approx(
        0.5
    )

    assert summary["relative_total_gap_percent"] == pytest.approx(
        100 * 0.5 / 58.5
    )


@pytest.mark.parametrize("policy", POLICIES)
def test_availability_statistics(policy):

    records = run_policy(policy)

    summary = summarize_advanced_records(records)

    assert summary["available_steps"] == 7

    assert summary["unavailable_steps"] == 1

    assert summary["availability_percent"] == 87.5

    assert summary["solution_losses"] == 1

    assert summary["solution_recoveries"] == 1

    assert summary["comparable_transitions"] == 5

    assert summary["switch_rate_percent"] == 40


@pytest.mark.parametrize("policy", POLICIES)
def test_event_accounting(policy):

    records = run_policy(policy)

    summary = summarize_advanced_records(records)

    assert sum(
        summary["event_counts"].values()
    ) == len(records)


def test_zero_threshold_equivalence():

    first = run_policy(
        SelectionPolicy.ALWAYS_BEST
    )

    second = run_policy(
        SelectionPolicy.THRESHOLD_BASED,
        threshold=0,
    )

    assert [
        r.selected_solution
        for r in first
    ] == [
        r.selected_solution
        for r in second
    ]


@pytest.mark.parametrize("policy", POLICIES)
def test_zero_cost_sequence(policy):

    records = run_policy(
        policy,
        frames=[
            {"A": 0, "B": 1},
            {"A": 0, "B": 0},
        ],
    )

    summary = summarize_advanced_records(records)

    assert summary["total_selected_cost"] == 0

    assert summary["total_objective_gap"] == 0

    assert summary["relative_total_gap_percent"] == 0


def test_empty_frames():

    with pytest.raises(ValueError):

        normalize_temporal_frames([])


@pytest.mark.parametrize(
    "frame",
    [
        {},
        {"A": -1},
        {"A": float("nan")},
        {"A": float("inf")},
        {"": 10},
    ],
)
def test_invalid_frames(frame):

    with pytest.raises(ValueError):

        normalize_temporal_frames([frame])


def test_invalid_frame_type():

    with pytest.raises(TypeError):

        normalize_temporal_frames([[10, 20]])


def test_invalid_policy():

    with pytest.raises(ValueError):

        evaluate_advanced_temporal_policy(
            FRAMES,
            policy="invalid",
        )


def test_invalid_config():

    with pytest.raises(TypeError):

        evaluate_advanced_temporal_policy(
            FRAMES,
            config="invalid",
        )


def test_empty_summary():

    with pytest.raises(ValueError):

        summarize_advanced_records([])


def test_mixed_policy_summary():

    first = run_policy(
        SelectionPolicy.ALWAYS_BEST
    )

    second = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )

    with pytest.raises(ValueError):

        summarize_advanced_records(
            first + second
        )


def test_invalid_record_sequence():

    records = run_policy(
        SelectionPolicy.ALWAYS_BEST
    )

    with pytest.raises(ValueError):

        summarize_advanced_records(
            list(reversed(records))
        )


def test_input_independence():

    frames = [
        {"A": 10},
        {"A": None, "B": 8},
    ]

    original = [
        frame.copy()
        for frame in frames
    ]

    run_policy(
        SelectionPolicy.THRESHOLD_BASED,
        frames=frames,
    )

    assert frames == original


def test_record_immutability():

    record = run_policy(
        SelectionPolicy.THRESHOLD_BASED
    )[0]

    with pytest.raises(AttributeError):

        record.step = 100