import pytest

from src.decision_policy import PolicyConfig

from src.solution_selection import (
    SelectionPolicy,
)

from src.feasibility_selection import (
    normalize_candidates,
    choose_feasible_solution,
)


POLICIES = list(SelectionPolicy)


@pytest.mark.parametrize("policy", POLICIES)
def test_initial_selection(policy):

    result = choose_feasible_solution(
        {"A": 10, "B": 8, "C": None},
        policy=policy,
    )

    assert result.selected_solution == "B"
    assert result.optimal_solution == "B"
    assert result.selected_cost == 8
    assert result.feasible_candidates == 2
    assert result.objective_gap == 0
    assert not result.changed
    assert result.reason == "initial_selection"


@pytest.mark.parametrize("policy", POLICIES)
def test_previous_unavailable(policy):

    result = choose_feasible_solution(
        {"A": None, "B": 12, "C": 15},
        previous_solution="A",
        policy=policy,
    )

    assert result.selected_solution == "B"
    assert result.selected_cost == 12
    assert result.changed

    assert (
        result.reason
        == "previous_solution_unavailable"
    )


@pytest.mark.parametrize("policy", POLICIES)
def test_previous_identifier_missing(policy):

    result = choose_feasible_solution(
        {"B": 12, "C": 15},
        previous_solution="A",
        policy=policy,
    )

    assert result.selected_solution == "B"
    assert result.changed


@pytest.mark.parametrize("policy", POLICIES)
@pytest.mark.parametrize(
    "previous",
    [None, "A"],
)
def test_no_feasible_solution(policy, previous):

    result = choose_feasible_solution(
        {"A": None, "B": None},
        previous_solution=previous,
        policy=policy,
    )

    assert result.selected_solution is None
    assert result.optimal_solution is None
    assert result.selected_cost is None
    assert result.objective_gap is None
    assert result.relative_gap is None
    assert result.feasible_candidates == 0

    assert result.changed == (
        previous is not None
    )

    assert (
        result.reason
        == "no_feasible_solution"
    )


@pytest.mark.parametrize(
    "candidate_cost,expected,changed",
    [
        (10.0, "A", False),
        (9.9, "A", False),
        (9.7, "A", False),
        (9.5, "B", True),
        (9.0, "B", True),
        (8.0, "B", True),
        (11.0, "A", False),
        (0.0, "B", True),
    ],
)
def test_threshold_selection(
    candidate_cost,
    expected,
    changed,
):

    result = choose_feasible_solution(
        {
            "A": 10,
            "B": candidate_cost,
            "C": None,
        },

        previous_solution="A",

        config=PolicyConfig(
            improvement_threshold=0.05
        ),
    )

    assert result.selected_solution == expected
    assert result.changed == changed

    assert result.optimal_cost == min(
        10,
        candidate_cost,
    )


@pytest.mark.parametrize(
    "candidate_cost",
    [0, 8, 9.5, 9.9, 10, 11],
)
def test_always_best(candidate_cost):

    result = choose_feasible_solution(
        {"A": 10, "B": candidate_cost},

        previous_solution="A",

        policy=SelectionPolicy.ALWAYS_BEST,
    )

    assert result.selected_cost == min(
        10,
        candidate_cost,
    )

    assert result.objective_gap == 0


@pytest.mark.parametrize("policy", POLICIES)
def test_equal_cost_stability(policy):

    result = choose_feasible_solution(
        {"A": 10, "B": 10, "C": 10},

        previous_solution="C",

        policy=policy,
    )

    assert result.selected_solution == "C"
    assert result.optimal_solution == "A"
    assert not result.changed


def test_deterministic_initial_tie():

    result = choose_feasible_solution(
        {"C": 5, "B": 5, "A": 5}
    )

    assert result.selected_solution == "A"


def test_objective_gap():

    result = choose_feasible_solution(
        {"A": 10, "B": 9.7},

        previous_solution="A",

        config=PolicyConfig(
            improvement_threshold=0.05
        ),
    )

    assert result.objective_gap == pytest.approx(
        0.3
    )

    assert result.relative_gap == pytest.approx(
        0.3 / 9.7
    )


@pytest.mark.parametrize("policy", POLICIES)
def test_zero_cost_solution(policy):

    result = choose_feasible_solution(
        {"A": 0, "B": 0, "C": None},

        previous_solution="A",

        policy=policy,
    )

    assert result.selected_cost == 0
    assert result.relative_gap == 0
    assert not result.changed


@pytest.mark.parametrize(
    "invalid_cost",
    [
        -1,
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_cost(invalid_cost):

    with pytest.raises(ValueError):

        choose_feasible_solution(
            {"A": invalid_cost}
        )


@pytest.mark.parametrize(
    "invalid_id",
    ["", " ", None, 123],
)
def test_invalid_identifier(invalid_id):

    with pytest.raises(ValueError):

        normalize_candidates(
            {invalid_id: 10}
        )


@pytest.mark.parametrize(
    "previous",
    ["", " ", 123],
)
def test_invalid_previous_identifier(previous):

    with pytest.raises(ValueError):

        choose_feasible_solution(
            {"A": 10},
            previous_solution=previous,
        )


def test_empty_candidates():

    with pytest.raises(ValueError):

        choose_feasible_solution({})


def test_invalid_candidate_type():

    with pytest.raises(TypeError):

        choose_feasible_solution([10, 20])


def test_invalid_policy():

    with pytest.raises(ValueError):

        choose_feasible_solution(
            {"A": 10},
            policy="unknown",
        )


def test_invalid_config():

    with pytest.raises(TypeError):

        choose_feasible_solution(
            {"A": 10},
            config="invalid",
        )


def test_input_not_modified():

    candidates = {
        "A": 10,
        "B": None,
        "C": 12,
    }

    original = candidates.copy()

    choose_feasible_solution(candidates)

    assert candidates == original


def test_result_immutability():

    result = choose_feasible_solution(
        {"A": 10}
    )

    with pytest.raises(AttributeError):

        result.selected_cost = 5