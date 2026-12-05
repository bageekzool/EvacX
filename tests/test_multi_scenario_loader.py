import json

import pytest

from src.multi_scenario_loader import (
    DEFAULT_FIRE_PATH,
    DEFAULT_FLOOD_PATH,
    SUPPORTED_HAZARDS,
    load_all_scenarios,
    filter_scenarios_by_hazard,
    summarize_scenarios,
)

from src.scenario_loader import (
    load_scenarios,
    ScenarioDefinition,
)


EXPECTED_IDS = {
    "fire_increasing_v1",
    "fire_recovery_v1",
    "fire_fluctuating_v1",
    "flood_increasing_v1",
    "flood_recovery_v1",
    "flood_fluctuating_v1",
}


@pytest.fixture
def scenarios():

    return load_all_scenarios()


def write_config(path, content):

    path.write_text(
        json.dumps(content),
        encoding="utf-8",
    )

    return path


def read_config(path):

    return json.loads(
        path.read_text(
            encoding="utf-8-sig"
        )
    )


def test_load_all_scenarios(scenarios):

    assert len(scenarios) == 6


def test_expected_scenario_ids(scenarios):

    assert set(scenarios) == EXPECTED_IDS


def test_supported_hazards(scenarios):

    actual = {
        scenario.hazard_type

        for scenario
        in scenarios.values()
    }

    assert actual == set(
        SUPPORTED_HAZARDS
    )


@pytest.mark.parametrize(
    "scenario_id",
    sorted(EXPECTED_IDS),
)
def test_timeline_length(
    scenarios,
    scenario_id,
):

    timeline = scenarios[
        scenario_id
    ].create_timeline()

    assert timeline.number_of_steps == 7

    assert timeline.last_step == 6


@pytest.mark.parametrize(
    "scenario_id",
    sorted(EXPECTED_IDS),
)
def test_intensity_range(
    scenarios,
    scenario_id,
):

    values = scenarios[
        scenario_id
    ].intensities

    assert len(values) == 7

    assert all(
        0.0 <= value <= 1.0
        for value in values
    )


@pytest.mark.parametrize(
    "hazard",
    SUPPORTED_HAZARDS,
)
def test_filter_by_hazard(
    scenarios,
    hazard,
):

    result = filter_scenarios_by_hazard(
        scenarios,
        hazard,
    )

    assert len(result) == 3

    assert all(
        scenario.hazard_type == hazard
        for scenario in result.values()
    )


@pytest.mark.parametrize(
    "pattern",
    [
        "increasing",
        "recovery",
        "fluctuating",
    ],
)
def test_controlled_intensity_equivalence(
    scenarios,
    pattern,
):

    fire = scenarios[
        f"fire_{pattern}_v1"
    ]

    flood = scenarios[
        f"flood_{pattern}_v1"
    ]

    assert (
        fire.intensities
        == flood.intensities
    )


def test_original_fire_preserved(scenarios):

    original = load_scenarios(
        DEFAULT_FIRE_PATH
    )

    for scenario_id, scenario in original.items():

        assert scenarios[
            scenario_id
        ] == scenario


def test_summary(scenarios):

    summary = summarize_scenarios(
        scenarios
    )

    assert summary[
        "simulation_only"
    ] is True

    assert summary[
        "number_of_scenarios"
    ] == 6

    assert summary[
        "number_of_hazard_types"
    ] == 2

    assert summary[
        "total_time_steps"
    ] == 42


@pytest.mark.parametrize(
    "hazard",
    SUPPORTED_HAZARDS,
)
def test_summary_by_hazard(
    scenarios,
    hazard,
):

    summary = summarize_scenarios(
        scenarios
    )

    assert summary[
        "scenarios_by_hazard"
    ][hazard] == 3

    assert summary[
        "steps_by_hazard"
    ][hazard] == 21


@pytest.mark.parametrize(
    "hazard",
    [
        "",
        "unknown",
        "earthquake",
        None,
    ],
)
def test_invalid_hazard(
    scenarios,
    hazard,
):

    with pytest.raises(ValueError):

        filter_scenarios_by_hazard(
            scenarios,
            hazard,
        )


def test_empty_summary():

    with pytest.raises(ValueError):

        summarize_scenarios({})


def test_missing_file(tmp_path):

    missing = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):

        load_all_scenarios(
            flood_path=missing
        )


def test_duplicate_scenario_id(tmp_path):

    content = read_config(
        DEFAULT_FLOOD_PATH
    )

    content["scenarios"][0][
        "scenario_id"
    ] = "fire_increasing_v1"

    path = write_config(
        tmp_path / "duplicate.json",
        content,
    )

    with pytest.raises(
        ValueError,
        match="Duplicate scenario ID",
    ):

        load_all_scenarios(
            flood_path=path
        )


def test_incorrect_hazard_type(tmp_path):

    content = read_config(
        DEFAULT_FLOOD_PATH
    )

    content["hazard_type"] = (
        "synthetic_fire"
    )

    path = write_config(
        tmp_path / "wrong_hazard.json",
        content,
    )

    with pytest.raises(ValueError):

        load_all_scenarios(
            flood_path=path
        )


def test_simulation_only_required(tmp_path):

    content = read_config(
        DEFAULT_FLOOD_PATH
    )

    content["simulation_only"] = False

    path = write_config(
        tmp_path / "invalid_simulation.json",
        content,
    )

    with pytest.raises(ValueError):

        load_all_scenarios(
            flood_path=path
        )


def test_empty_scenarios_rejected(tmp_path):

    content = read_config(
        DEFAULT_FLOOD_PATH
    )

    content["scenarios"] = []

    path = write_config(
        tmp_path / "empty.json",
        content,
    )

    with pytest.raises(ValueError):

        load_all_scenarios(
            flood_path=path
        )


def test_repeated_loading():

    first = load_all_scenarios()

    second = load_all_scenarios()

    assert first == second

    assert first is not second


def test_filter_does_not_modify_original(
    scenarios,
):

    original_ids = set(scenarios)

    result = filter_scenarios_by_hazard(
        scenarios,
        "synthetic_flood",
    )

    result.clear()

    assert set(scenarios) == original_ids


def test_partial_collection_summary(scenarios):

    filtered = filter_scenarios_by_hazard(
        scenarios,
        "synthetic_flood",
    )

    summary = summarize_scenarios(
        filtered
    )

    assert summary[
        "number_of_scenarios"
    ] == 3

    assert summary[
        "number_of_hazard_types"
    ] == 1

    assert summary[
        "total_time_steps"
    ] == 21