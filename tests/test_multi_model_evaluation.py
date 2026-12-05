import math

import pytest

from src.multi_model_evaluation import (
    ModelEvaluationConfig,
    MultiModelEvaluationEngine,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from src.scenario_loader import (
    ScenarioDefinition,
)


DISTANCES = (
    0.0,
    50.0,
    100.0,
    150.0,
    200.0,
    250.0,
    300.0,
    400.0,
)

PATTERNS = [
    "increasing",
    "recovery",
    "fluctuating",
]

SCENARIO_IDS = [
    f"{hazard}_{pattern}_v1"

    for hazard in ["fire", "flood"]

    for pattern in PATTERNS
]


@pytest.fixture
def scenarios():

    return load_all_scenarios()


@pytest.fixture
def engine():

    return MultiModelEvaluationEngine(
        DISTANCES,
        ModelEvaluationConfig(
            radius_m=300,
            flood_shape=2,
        ),
    )


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_number_of_frames(
    engine,
    scenarios,
    scenario_id,
):

    frames = engine.evaluate_scenario(
        scenarios[scenario_id]
    )

    assert len(frames) == 7

    assert [
        frame.step
        for frame in frames
    ] == list(range(7))


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_frame_intensities(
    engine,
    scenarios,
    scenario_id,
):

    scenario = scenarios[scenario_id]

    frames = engine.evaluate_scenario(
        scenario
    )

    assert tuple(
        frame.intensity
        for frame in frames
    ) == scenario.intensities


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_risk_range(
    engine,
    scenarios,
    scenario_id,
):

    frames = engine.evaluate_scenario(
        scenarios[scenario_id]
    )

    for frame in frames:

        assert len(frame.risk_values) == (
            len(DISTANCES)
        )

        assert all(
            math.isfinite(value)
            and 0 <= value <= 1

            for value in frame.risk_values
        )


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_independent_formula(
    engine,
    scenarios,
    scenario_id,
):

    frames = engine.evaluate_scenario(
        scenarios[scenario_id]
    )

    exponent = (
        1.0
        if scenario_id.startswith("fire_")
        else 2.0
    )

    for frame in frames:

        for distance, risk in zip(
            frame.distances_m,
            frame.risk_values,
        ):

            expected = (
                frame.intensity
                * max(
                    0.0,
                    1.0 - distance / 300.0,
                ) ** exponent
            )

            assert risk == pytest.approx(
                expected
            )


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_center_and_boundary(
    engine,
    scenarios,
    scenario_id,
):

    frames = engine.evaluate_scenario(
        scenarios[scenario_id]
    )

    for frame in frames:

        assert frame.risk_values[0] == (
            pytest.approx(frame.intensity)
        )

        assert frame.risk_values[-1] == 0.0

        assert frame.risk_values[-2] == 0.0


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_model_selection(
    engine,
    scenarios,
    scenario_id,
):

    frame = engine.evaluate_frame(
        scenarios[scenario_id],
        0,
    )

    if scenario_id.startswith("fire_"):

        assert frame.model_name == "linear"

        assert frame.shape == 1.0

    else:

        assert frame.model_name == "power"

        assert frame.shape == 2.0


@pytest.mark.parametrize(
    "pattern",
    PATTERNS,
)
def test_linear_equivalence(
    scenarios,
    pattern,
):

    engine = MultiModelEvaluationEngine(
        DISTANCES,

        ModelEvaluationConfig(
            flood_shape=1.0,
        ),
    )

    fire_frames = engine.evaluate_scenario(
        scenarios[f"fire_{pattern}_v1"]
    )

    flood_frames = engine.evaluate_scenario(
        scenarios[f"flood_{pattern}_v1"]
    )

    for fire, flood in zip(
        fire_frames,
        flood_frames,
    ):

        assert fire.intensity == flood.intensity

        assert fire.risk_values == pytest.approx(
            flood.risk_values
        )


@pytest.mark.parametrize(
    "pattern",
    PATTERNS,
)
def test_power_model_comparison(
    engine,
    scenarios,
    pattern,
):

    fire_frames = engine.evaluate_scenario(
        scenarios[f"fire_{pattern}_v1"]
    )

    flood_frames = engine.evaluate_scenario(
        scenarios[f"flood_{pattern}_v1"]
    )

    for fire, flood in zip(
        fire_frames,
        flood_frames,
    ):

        assert all(
            power <= linear + 1e-12

            for linear, power in zip(
                fire.risk_values,
                flood.risk_values,
            )
        )


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_record_statistics(
    engine,
    scenarios,
    scenario_id,
):

    frame = engine.evaluate_frame(
        scenarios[scenario_id],
        3,
    )

    record = frame.to_record()

    assert record["simulation_only"] is True

    assert record["number_of_samples"] == 8

    assert record["minimum_risk"] == min(
        frame.risk_values
    )

    assert record["maximum_risk"] == max(
        frame.risk_values
    )

    assert record["mean_risk"] == (
        pytest.approx(
            sum(frame.risk_values) / 8
        )
    )

    assert record["positive_samples"] == sum(
        value > 0

        for value in frame.risk_values
    )


@pytest.mark.parametrize(
    "scenario_id",
    SCENARIO_IDS,
)
def test_reproducibility(
    engine,
    scenarios,
    scenario_id,
):

    scenario = scenarios[scenario_id]

    first = engine.evaluate_scenario(
        scenario
    )

    second = engine.evaluate_scenario(
        scenario
    )

    assert first == second


@pytest.mark.parametrize(
    "distances",
    [
        (),
        (-1,),
        (float("nan"),),
        (float("inf"),),
    ],
)
def test_invalid_distances(distances):

    with pytest.raises(ValueError):

        MultiModelEvaluationEngine(
            distances
        )


@pytest.mark.parametrize(
    "radius",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_radius(radius):

    with pytest.raises(ValueError):

        ModelEvaluationConfig(
            radius_m=radius
        )


@pytest.mark.parametrize(
    "shape",
    [0, -1, float("nan"), float("inf")],
)
def test_invalid_shape(shape):

    with pytest.raises(ValueError):

        ModelEvaluationConfig(
            flood_shape=shape
        )


def test_invalid_config_type():

    with pytest.raises(TypeError):

        MultiModelEvaluationEngine(
            DISTANCES,
            config="invalid",
        )


def test_invalid_scenario_type(engine):

    with pytest.raises(TypeError):

        engine.evaluate_frame(
            None,
            0,
        )


def test_unsupported_hazard(engine):

    scenario = ScenarioDefinition(
        scenario_id="unsupported_v1",

        name="Unsupported test",

        description="Validation only",

        hazard_type="unsupported",

        intensities=(0.0, 0.5),
    )

    with pytest.raises(ValueError):

        engine.evaluate_frame(
            scenario,
            0,
        )


@pytest.mark.parametrize(
    "step,exception",
    [
        (-1, ValueError),
        (True, (TypeError, ValueError)),
        (1.5, (TypeError, ValueError)),
        (100, (IndexError, ValueError)),
    ],
)
def test_invalid_steps(
    engine,
    scenarios,
    step,
    exception,
):

    with pytest.raises(exception):

        engine.evaluate_frame(
            scenarios["fire_increasing_v1"],
            step,
        )


def test_input_independence():

    distances = [0, 50, 100]

    engine = MultiModelEvaluationEngine(
        distances
    )

    distances.append(200)

    assert engine.distances_m == (
        0.0,
        50.0,
        100.0,
    )


def test_frame_immutability(
    engine,
    scenarios,
):

    frame = engine.evaluate_frame(
        scenarios["fire_increasing_v1"],
        0,
    )

    with pytest.raises(AttributeError):

        frame.intensity = 0.9