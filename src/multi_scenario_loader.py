from pathlib import Path

from src.scenario_loader import load_scenarios


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CONFIG_DIR = PROJECT_ROOT / "configs"

DEFAULT_FIRE_PATH = CONFIG_DIR / "fire_scenarios.json"

DEFAULT_FLOOD_PATH = CONFIG_DIR / "flood_scenarios.json"

SUPPORTED_HAZARDS = (
    "synthetic_fire",
    "synthetic_flood",
)


def load_all_scenarios(
    fire_path=DEFAULT_FIRE_PATH,
    flood_path=DEFAULT_FLOOD_PATH,
):

    sources = (
        (fire_path, "synthetic_fire"),
        (flood_path, "synthetic_flood"),
    )

    combined = {}

    for path, expected_hazard in sources:

        scenarios = load_scenarios(Path(path))

        if not scenarios:

            raise ValueError(
                f"No scenarios found in {path}"
            )

        for scenario_id, scenario in scenarios.items():

            if scenario.hazard_type != expected_hazard:

                raise ValueError(
                    f"Unexpected hazard type: "
                    f"{scenario.hazard_type}"
                )

            if scenario_id in combined:

                raise ValueError(
                    f"Duplicate scenario ID: "
                    f"{scenario_id}"
                )

            combined[scenario_id] = scenario

    return combined


def filter_scenarios_by_hazard(
    scenarios,
    hazard_type,
):

    if hazard_type not in SUPPORTED_HAZARDS:

        raise ValueError(
            f"Unsupported hazard type: "
            f"{hazard_type}"
        )

    return {
        scenario_id: scenario

        for scenario_id, scenario
        in scenarios.items()

        if scenario.hazard_type == hazard_type
    }


def summarize_scenarios(scenarios):

    if not scenarios:

        raise ValueError(
            "Scenario collection cannot be empty."
        )

    hazard_counts = {
        hazard: 0
        for hazard in SUPPORTED_HAZARDS
    }

    hazard_steps = {
        hazard: 0
        for hazard in SUPPORTED_HAZARDS
    }

    total_steps = 0

    for scenario in scenarios.values():

        hazard = scenario.hazard_type

        if hazard not in SUPPORTED_HAZARDS:

            raise ValueError(
                f"Unsupported hazard type: {hazard}"
            )

        timeline = scenario.create_timeline()

        number_of_steps = timeline.number_of_steps

        hazard_counts[hazard] += 1

        hazard_steps[hazard] += number_of_steps

        total_steps += number_of_steps

    return {
        "simulation_only": True,

        "number_of_scenarios":
            len(scenarios),

        "number_of_hazard_types":
            sum(
                count > 0
                for count in hazard_counts.values()
            ),

        "total_time_steps":
            total_steps,

        "scenarios_by_hazard":
            hazard_counts,

        "steps_by_hazard":
            hazard_steps,
    }


def main():

    import json

    print("=" * 75)

    print("M3.1.2 - MULTI-SCENARIO DEFINITIONS")

    print("=" * 75)

    scenarios = load_all_scenarios()

    for scenario_id, scenario in scenarios.items():

        timeline = scenario.create_timeline()

        print(
            f"\nScenario: {scenario_id}"
        )

        print(
            f"Hazard: {scenario.hazard_type}"
        )

        print(
            f"Steps: {timeline.number_of_steps}"
        )

        print(
            f"Intensities: "
            f"{list(scenario.intensities)}"
        )

    summary = summarize_scenarios(
        scenarios
    )

    assert summary[
        "number_of_scenarios"
    ] == 6

    assert summary[
        "number_of_hazard_types"
    ] == 2

    assert summary[
        "total_time_steps"
    ] == 42

    assert summary[
        "scenarios_by_hazard"
    ] == {
        "synthetic_fire": 3,
        "synthetic_flood": 3,
    }

    report_dir = (
        PROJECT_ROOT / "reports" / "tables"
    )

    report_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = (
        report_dir
        / "multi_scenario_summary.json"
    )

    with output.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL SUMMARY")

    print("-" * 75)

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print("\nSaved:", output)

    print(
        "\nMulti-scenario definitions: PASSED"
    )


if __name__ == "__main__":
    main()