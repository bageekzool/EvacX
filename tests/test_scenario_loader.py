import json
import math

import pytest

from dataclasses import FrozenInstanceError

from src.scenario_loader import (
    DEFAULT_SCENARIO_PATH,
    ScenarioDefinition,
    load_scenarios,
    get_scenario,
)


@pytest.fixture
def document():

    return {
        "schema_version": 1,
        "simulation_only": True,
        "hazard_type": "synthetic_fire",
        "scenarios": [
            {
                "scenario_id": "test_v1",
                "name": "Test scenario",
                "description": "Synthetic test",
                "intensities": [
                    0.0,
                    0.5,
                    1.0,
                ],
            }
        ],
    }


def write_document(
    tmp_path,
    document,
):

    path = tmp_path / "scenarios.json"

    path.write_text(
        json.dumps(document),
        encoding="utf-8",
    )

    return path


def test_default_configuration():

    assert DEFAULT_SCENARIO_PATH.is_file()

    scenarios = load_scenarios()

    assert len(scenarios) == 3


def test_default_scenario_ids():

    scenarios = load_scenarios()

    assert set(scenarios) == {
        "fire_increasing_v1",
        "fire_recovery_v1",
        "fire_fluctuating_v1",
    }


def test_load_scenario(
    tmp_path,
    document,
):

    path = write_document(
        tmp_path,
        document,
    )

    scenarios = load_scenarios(path)

    assert "test_v1" in scenarios

    scenario = scenarios["test_v1"]

    assert scenario.intensities == (
        0.0, 0.5, 1.0
    )


def test_get_scenario():

    scenario = get_scenario(
        "fire_increasing_v1"
    )

    assert scenario.scenario_id == (
        "fire_increasing_v1"
    )


def test_unknown_scenario():

    with pytest.raises(KeyError):

        get_scenario("missing")


def test_missing_file(tmp_path):

    with pytest.raises(FileNotFoundError):

        load_scenarios(
            tmp_path / "missing.json"
        )


def test_invalid_json(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_text(
        "{invalid json",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):

        load_scenarios(path)


@pytest.mark.parametrize(
    "version",
    [0, 2, "1", True, None],
)
def test_invalid_version(
    tmp_path,
    document,
    version,
):

    document["schema_version"] = version

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


@pytest.mark.parametrize(
    "value",
    [False, None, 1, "true"],
)
def test_simulation_only(
    tmp_path,
    document,
    value,
):

    document["simulation_only"] = value

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


@pytest.mark.parametrize(
    "entries",
    [[], None, {}, "invalid"],
)
def test_invalid_scenario_list(
    tmp_path,
    document,
    entries,
):

    document["scenarios"] = entries

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


def test_duplicate_ids(
    tmp_path,
    document,
):

    document["scenarios"].append(
        document["scenarios"][0].copy()
    )

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


@pytest.mark.parametrize(
    "field",
    [
        "scenario_id",
        "name",
        "description",
        "intensities",
    ],
)
def test_missing_required_field(
    tmp_path,
    document,
    field,
):

    del document["scenarios"][0][field]

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


@pytest.mark.parametrize(
    "value",
    [
        -0.1,
        1.1,
        math.nan,
        math.inf,
        -math.inf,
        "0.5",
        True,
        None,
    ],
)
def test_invalid_intensity(
    tmp_path,
    document,
    value,
):

    document["scenarios"][0][
        "intensities"
    ] = [0.0, value]

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


def test_empty_intensities(
    tmp_path,
    document,
):

    document["scenarios"][0][
        "intensities"
    ] = []

    path = write_document(
        tmp_path,
        document,
    )

    with pytest.raises(ValueError):

        load_scenarios(path)


def test_timeline_integration():

    scenario = get_scenario(
        "fire_recovery_v1"
    )

    timeline = scenario.create_timeline()

    assert timeline.number_of_steps == 7

    assert timeline.frame_at(3).intensity == 1.0

    assert timeline.frame_at(6).intensity == 0.0


def test_timeline_independence():

    scenario = get_scenario(
        "fire_increasing_v1"
    )

    first = scenario.create_timeline()

    second = scenario.create_timeline()

    assert first is not second

    assert first.frames() == second.frames()


def test_definition_immutable():

    scenario = get_scenario(
        "fire_increasing_v1"
    )

    with pytest.raises(FrozenInstanceError):

        scenario.name = "Changed"


def test_scenario_summary():

    scenario = ScenarioDefinition(
        scenario_id="summary_test",
        name="Summary test",
        description="Synthetic scenario",
        hazard_type="synthetic_fire",
        intensities=(0.0, 0.5, 1.0),
    )

    summary = scenario.summary()

    assert summary["number_of_steps"] == 3

    assert summary["minimum_intensity"] == 0.0

    assert summary["maximum_intensity"] == 1.0

    assert summary["mean_intensity"] == 0.5


def test_total_frames():

    scenarios = load_scenarios()

    total = sum(
        scenario.create_timeline().number_of_steps
        for scenario in scenarios.values()
    )

    assert total == 21