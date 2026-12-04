import math
import random

import pytest

from dataclasses import FrozenInstanceError

from src.synthetic_cost_generator import (
    CostPattern,
    GeneratorConfig,
    clamp_cost,
    generate_cost_frames,
    summarize_frames,
)

from src.temporal_policy import (
    normalize_frames,
    evaluate_temporal_policy,
)

from src.solution_selection import (
    SelectionPolicy,
)


@pytest.fixture
def config():

    return GeneratorConfig(
        number_of_steps=50,
        number_of_solutions=5,
        seed=42,
    )


def test_default_configuration():

    config = GeneratorConfig()

    assert config.number_of_steps == 50

    assert config.number_of_solutions == 5

    assert config.seed == 42


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_frame_count(config, pattern):

    frames = generate_cost_frames(
        pattern,
        config,
    )

    assert len(frames) == 50


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_solution_count(config, pattern):

    frames = generate_cost_frames(
        pattern,
        config,
    )

    assert all(
        len(frame) == 5
        for frame in frames
    )


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_cost_bounds(config, pattern):

    frames = generate_cost_frames(
        pattern,
        config,
    )

    assert all(
        1.0 <= value <= 100.0
        for frame in frames
        for value in frame.values()
    )


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_reproducibility(config, pattern):

    first = generate_cost_frames(
        pattern,
        config,
    )

    second = generate_cost_frames(
        pattern,
        config,
    )

    assert first == second


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_different_seeds(pattern):

    first = generate_cost_frames(
        pattern,
        GeneratorConfig(seed=42),
    )

    second = generate_cost_frames(
        pattern,
        GeneratorConfig(seed=43),
    )

    assert first != second


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_consistent_solution_ids(
    config,
    pattern,
):

    frames = generate_cost_frames(
        pattern,
        config,
    )

    expected = {
        "S00",
        "S01",
        "S02",
        "S03",
        "S04",
    }

    assert all(
        set(frame) == expected
        for frame in frames
    )


def test_same_initial_frame(config):

    frames = [
        generate_cost_frames(
            pattern,
            config,
        )[0]
        for pattern in CostPattern
    ]

    assert all(
        frame == frames[0]
        for frame in frames
    )


def test_distinct_patterns(config):

    results = [
        generate_cost_frames(
            pattern,
            config,
        )
        for pattern in CostPattern
    ]

    for i in range(len(results)):

        for j in range(i + 1, len(results)):

            assert results[i] != results[j]


def test_frame_independence(config):

    frames = generate_cost_frames(
        CostPattern.STABLE,
        config,
    )

    previous = frames[1].copy()

    frames[0]["S00"] = 9999

    assert frames[1] == previous


def test_global_random_state(config):

    original = random.getstate()

    generate_cost_frames(
        CostPattern.FLUCTUATING,
        config,
    )

    assert random.getstate() == original


@pytest.mark.parametrize(
    "steps",
    [0, 1, -1],
)
def test_invalid_steps(steps):

    with pytest.raises(ValueError):

        GeneratorConfig(
            number_of_steps=steps
        )


@pytest.mark.parametrize(
    "steps",
    [1.5, "50", True],
)
def test_invalid_step_type(steps):

    with pytest.raises(TypeError):

        GeneratorConfig(
            number_of_steps=steps
        )


@pytest.mark.parametrize(
    "solutions",
    [0, 1, -1],
)
def test_invalid_solutions(solutions):

    with pytest.raises(ValueError):

        GeneratorConfig(
            number_of_solutions=solutions
        )


@pytest.mark.parametrize(
    "solutions",
    [2.5, "5", True],
)
def test_invalid_solution_type(solutions):

    with pytest.raises(TypeError):

        GeneratorConfig(
            number_of_solutions=solutions
        )


@pytest.mark.parametrize(
    "seed",
    [1.5, "42", True, None],
)
def test_invalid_seed(seed):

    with pytest.raises(TypeError):

        GeneratorConfig(seed=seed)


@pytest.mark.parametrize(
    "minimum",
    [0, -1, math.nan, math.inf],
)
def test_invalid_minimum(minimum):

    with pytest.raises(ValueError):

        GeneratorConfig(
            minimum_cost=minimum
        )


@pytest.mark.parametrize(
    "maximum",
    [0, 1, math.nan, math.inf],
)
def test_invalid_maximum(maximum):

    with pytest.raises(ValueError):

        GeneratorConfig(
            maximum_cost=maximum
        )


@pytest.mark.parametrize(
    "value, expected",
    [
        (-10, 1),
        (0, 1),
        (50, 50),
        (100, 100),
        (200, 100),
    ],
)
def test_clamp_cost(
    config,
    value,
    expected,
):

    assert clamp_cost(
        value,
        config,
    ) == expected


def test_custom_configuration():

    config = GeneratorConfig(
        number_of_steps=20,
        number_of_solutions=3,
        seed=10,
        minimum_cost=5,
        maximum_cost=20,
    )

    frames = generate_cost_frames(
        CostPattern.GRADUAL,
        config,
    )

    assert len(frames) == 20

    assert all(
        len(frame) == 3
        for frame in frames
    )

    assert all(
        5 <= value <= 20
        for frame in frames
        for value in frame.values()
    )


def test_invalid_pattern(config):

    with pytest.raises(ValueError):

        generate_cost_frames(
            "unknown",
            config,
        )


def test_invalid_config():

    with pytest.raises(TypeError):

        generate_cost_frames(
            CostPattern.STABLE,
            "invalid",
        )


def test_string_pattern(config):

    first = generate_cost_frames(
        "stable",
        config,
    )

    second = generate_cost_frames(
        CostPattern.STABLE,
        config,
    )

    assert first == second


def test_config_immutable(config):

    with pytest.raises(FrozenInstanceError):

        config.seed = 100


def test_summary(config):

    frames = generate_cost_frames(
        CostPattern.STABLE,
        config,
    )

    summary = summarize_frames(
        frames
    )

    assert summary[
        "number_of_steps"
    ] == 50

    assert summary[
        "number_of_solutions"
    ] == 5

    assert summary[
        "total_cost_values"
    ] == 250

    assert summary[
        "minimum_cost"
    ] >= 1

    assert summary[
        "maximum_cost"
    ] <= 100


def test_manual_summary():

    frames = [
        {"A": 10, "B": 20},
        {"A": 12, "B": 16},
    ]

    summary = summarize_frames(
        frames
    )

    assert summary[
        "mean_cost"
    ] == pytest.approx(14.5)

    assert summary[
        "mean_absolute_temporal_change"
    ] == pytest.approx(3.0)

    assert summary[
        "maximum_absolute_temporal_change"
    ] == pytest.approx(4.0)


def test_empty_summary():

    with pytest.raises(ValueError):

        summarize_frames([])


@pytest.mark.parametrize(
    "pattern",
    list(CostPattern),
)
def test_temporal_policy_integration(
    config,
    pattern,
):

    frames = generate_cost_frames(
        pattern,
        config,
    )

    normalized = normalize_frames(
        frames
    )

    assert len(normalized) == 50

    for policy in SelectionPolicy:

        records = evaluate_temporal_policy(
            frames,
            policy,
        )

        assert len(records) == 50

        for record in records:

            assert (
                record.selected_cost
                >= record.optimal_cost
            )

            assert record.objective_gap >= 0

            if policy == SelectionPolicy.ALWAYS_BEST:

                assert record.objective_gap == (
                    pytest.approx(
                        0.0,
                        abs=1e-8,
                    )
                )