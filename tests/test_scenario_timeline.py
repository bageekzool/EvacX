import math

import pytest

from dataclasses import FrozenInstanceError

from src.scenario_timeline import (
    ScenarioFrame,
    ScenarioTimeline,
)


@pytest.fixture
def timeline():

    return ScenarioTimeline(
        [0.1, 0.3, 0.5, 0.7, 0.9, 0.6, 0.2]
    )


def test_number_of_steps(timeline):

    assert timeline.number_of_steps == 7


def test_last_step(timeline):

    assert timeline.last_step == 6


def test_frame_order(timeline):

    assert [
        frame.step
        for frame in timeline.frames()
    ] == list(range(7))


@pytest.mark.parametrize(
    "step, expected",
    [
        (0, 0.1),
        (1, 0.3),
        (2, 0.5),
        (3, 0.7),
        (4, 0.9),
        (5, 0.6),
        (6, 0.2),
    ],
)
def test_frame_at(
    timeline,
    step,
    expected,
):

    frame = timeline.frame_at(step)

    assert frame.step == step

    assert frame.intensity == (
        pytest.approx(expected)
    )


def test_empty_timeline():

    with pytest.raises(ValueError):

        ScenarioTimeline([])


def test_single_frame():

    timeline = ScenarioTimeline([0.5])

    assert timeline.number_of_steps == 1

    assert timeline.last_step == 0

    assert timeline.frame_at(0).intensity == 0.5


@pytest.mark.parametrize(
    "intensity",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
        -math.inf,
    ],
)
def test_invalid_intensity(intensity):

    with pytest.raises(ValueError):

        ScenarioTimeline(
            [0.1, intensity]
        )


def test_boundary_intensities():

    timeline = ScenarioTimeline(
        [0.0, 1.0]
    )

    assert timeline.frame_at(0).intensity == 0.0

    assert timeline.frame_at(1).intensity == 1.0


def test_negative_step(timeline):

    with pytest.raises(ValueError):

        timeline.frame_at(-1)


def test_out_of_range_step(timeline):

    with pytest.raises(IndexError):

        timeline.frame_at(7)


@pytest.mark.parametrize(
    "step",
    [
        1.5,
        "1",
        None,
        True,
    ],
)
def test_invalid_step_type(timeline, step):

    with pytest.raises(TypeError):

        timeline.frame_at(step)


def test_frame_immutability(timeline):

    frame = timeline.frame_at(0)

    with pytest.raises(FrozenInstanceError):

        frame.intensity = 0.8


def test_input_independence():

    values = [0.1, 0.2]

    timeline = ScenarioTimeline(values)

    values[0] = 0.9

    assert timeline.frame_at(0).intensity == 0.1


def test_reproducibility():

    values = [0.1, 0.5, 0.9]

    first = ScenarioTimeline(values)

    second = ScenarioTimeline(values)

    assert first.frames() == second.frames()


def test_to_records():

    timeline = ScenarioTimeline(
        [0.2, 0.8]
    )

    assert timeline.to_records() == [
        {
            "step": 0,
            "intensity": 0.2,
        },
        {
            "step": 1,
            "intensity": 0.8,
        },
    ]


def test_records_independence(timeline):

    records = timeline.to_records()

    records[0]["intensity"] = 1.0

    assert timeline.frame_at(0).intensity == 0.1


def test_direct_frame_creation():

    frame = ScenarioFrame(
        step=3,
        intensity=0.5,
    )

    assert frame.step == 3

    assert frame.intensity == 0.5


def test_invalid_direct_frame():

    with pytest.raises(ValueError):

        ScenarioFrame(
            step=-1,
            intensity=0.5,
        )   