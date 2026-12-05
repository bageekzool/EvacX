import pytest

from src.weight_analysis import (
    WeightCombination,
    generate_weight_combinations,
)

from src.multi_objective_evaluation import (
    ObjectiveCandidate,
    normalize_candidates,
    dominates,
    find_pareto_front,
    evaluate_weighted_candidates,
)


def candidate(name, distance, risk):

    return ObjectiveCandidate(
        name, distance, risk
    )


BALANCED = (
    candidate("A", 10, 8),
    candidate("B", 14, 4),
    candidate("C", 20, 1),
)

DOMINANT = (
    candidate("A", 5, 2),
    candidate("B", 8, 4),
    candidate("C", 12, 6),
)

UNSUPPORTED = (
    candidate("A", 1, 9),
    candidate("B", 6, 6),
    candidate("C", 9, 1),
)

WEIGHTS = generate_weight_combinations()


@pytest.mark.parametrize("weights", WEIGHTS)
def test_independent_objective(weights):

    result = evaluate_weighted_candidates(
        BALANCED, weights
    )

    expected = min(
        weights.distance_weight * item.distance_value
        + weights.risk_weight * item.risk_value
        for item in BALANCED
    )

    assert result.objective_value == pytest.approx(
        expected
    )


@pytest.mark.parametrize("weights", WEIGHTS)
def test_dominant_solution(weights):

    result = evaluate_weighted_candidates(
        DOMINANT, weights
    )

    assert result.selected_solution == "A"
    assert result.pareto_efficient


@pytest.mark.parametrize("weights", WEIGHTS)
def test_unsupported_solution(weights):

    result = evaluate_weighted_candidates(
        UNSUPPORTED, weights
    )

    assert result.selected_solution != "B"
    assert result.pareto_efficient


def test_unsupported_point_is_pareto_efficient():

    front = find_pareto_front(UNSUPPORTED)

    assert {
        item.solution_id for item in front
    } == {"A", "B", "C"}


@pytest.mark.parametrize(
    "alpha,beta,expected",
    [
        (1, 0, "A"),
        (0, 1, "C"),
        (0.4, 0.6, "B"),
        (0.6, 0.4, "A"),
        (0.2, 0.8, "C"),
    ],
)
def test_expected_weight_selection(
    alpha, beta, expected
):

    result = evaluate_weighted_candidates(
        BALANCED,
        WeightCombination(alpha, beta),
    )

    assert result.selected_solution == expected


def test_equal_objectives():

    candidates = (
        candidate("A", 5, 5),
        candidate("B", 5, 5),
    )

    result = evaluate_weighted_candidates(
        candidates,
        WeightCombination(0.5, 0.5),
    )

    assert result.selected_solution == "A"

    assert result.optimal_solution_ids == (
        "A", "B"
    )


def test_pareto_preference_at_zero_weight():

    candidates = (
        candidate("A", 5, 8),
        candidate("B", 5, 2),
    )

    result = evaluate_weighted_candidates(
        candidates,
        WeightCombination(1, 0),
    )

    assert result.selected_solution == "B"
    assert result.pareto_efficient


def test_dominance():

    assert dominates(
        DOMINANT[0], DOMINANT[1]
    )

    assert not dominates(
        DOMINANT[1], DOMINANT[0]
    )


def test_equal_points_do_not_dominate():

    first = candidate("A", 5, 5)
    second = candidate("B", 5, 5)

    assert not dominates(first, second)
    assert not dominates(second, first)


def test_pareto_front():

    front = find_pareto_front(DOMINANT)

    assert len(front) == 1
    assert front[0].solution_id == "A"


@pytest.mark.parametrize(
    "distance,risk",
    [
        (-1, 5),
        (5, -1),
        (float("nan"), 5),
        (5, float("nan")),
        (float("inf"), 5),
        (5, float("inf")),
    ],
)
def test_invalid_objectives(distance, risk):

    with pytest.raises(ValueError):
        candidate("A", distance, risk)


@pytest.mark.parametrize(
    "identifier", ["", " ", None, 123]
)
def test_invalid_identifier(identifier):

    with pytest.raises(ValueError):
        candidate(identifier, 5, 5)


def test_empty_candidates():

    with pytest.raises(ValueError):
        normalize_candidates([])


def test_invalid_candidate_type():

    with pytest.raises(TypeError):
        normalize_candidates([10, 20])


def test_duplicate_candidates():

    with pytest.raises(ValueError):

        normalize_candidates([
            candidate("A", 1, 2),
            candidate("A", 3, 4),
        ])


def test_invalid_weights():

    with pytest.raises(TypeError):

        evaluate_weighted_candidates(
            BALANCED, (0.4, 0.6)
        )


def test_serialization():

    result = evaluate_weighted_candidates(
        BALANCED,
        WeightCombination(0.4, 0.6),
    )

    record = result.to_dict()

    assert record["weight_id"] == "d0.4_r0.6"
    assert record["selected_solution"] == "B"


def test_result_immutability():

    result = evaluate_weighted_candidates(
        BALANCED,
        WeightCombination(0.4, 0.6),
    )

    with pytest.raises(AttributeError):
        result.selected_solution = "C"


def test_order_independence():

    weights = WeightCombination(0.4, 0.6)

    first = evaluate_weighted_candidates(
        BALANCED, weights
    )

    second = evaluate_weighted_candidates(
        reversed(BALANCED), weights
    )

    assert first == second