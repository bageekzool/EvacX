import json

from dataclasses import dataclass
from pathlib import Path

from src.scenario_timeline import ScenarioTimeline


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_SCENARIO_PATH = (
    PROJECT_ROOT / "configs" / "fire_scenarios.json"
)


def validate_text(value, name):

    if not isinstance(value, str):
        raise ValueError(
            f"{name} must be a string."
        )

    value = value.strip()

    if not value:
        raise ValueError(
            f"{name} cannot be empty."
        )

    return value


@dataclass(frozen=True)
class ScenarioDefinition:

    scenario_id: str
    name: str
    description: str
    hazard_type: str
    intensities: tuple

    def __post_init__(self):

        for field_name in [
            "scenario_id",
            "name",
            "description",
            "hazard_type",
        ]:

            value = validate_text(
                getattr(self, field_name),
                field_name,
            )

            object.__setattr__(
                self,
                field_name,
                value,
            )

        timeline = ScenarioTimeline(
            self.intensities
        )

        normalized = tuple(
            frame.intensity
            for frame in timeline.frames()
        )

        object.__setattr__(
            self,
            "intensities",
            normalized,
        )

    def create_timeline(self):

        return ScenarioTimeline(
            self.intensities
        )

    def summary(self):

        return {
            "scenario_id": self.scenario_id,
            "name": self.name,
            "hazard_type": self.hazard_type,
            "number_of_steps": len(
                self.intensities
            ),
            "minimum_intensity": min(
                self.intensities
            ),
            "maximum_intensity": max(
                self.intensities
            ),
            "mean_intensity": (
                sum(self.intensities)
                / len(self.intensities)
            ),
        }


def load_scenarios(
    path=DEFAULT_SCENARIO_PATH,
):

    path = Path(path)

    if not path.is_file():

        raise FileNotFoundError(
            f"Scenario file not found: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        document = json.load(file)

    if not isinstance(document, dict):

        raise ValueError(
            "Scenario document must be an object."
        )

    version = document.get(
        "schema_version"
    )

    if type(version) is not int or version != 1:

        raise ValueError(
            "Unsupported schema version."
        )

    if document.get(
        "simulation_only"
    ) is not True:

        raise ValueError(
            "Only synthetic simulations are supported."
        )

    hazard_type = validate_text(
        document.get("hazard_type"),
        "hazard_type",
    )

    entries = document.get(
        "scenarios"
    )

    if not isinstance(entries, list):

        raise ValueError(
            "Scenarios must be a list."
        )

    if not entries:

        raise ValueError(
            "Scenario list cannot be empty."
        )

    scenarios = {}

    for entry in entries:

        if not isinstance(entry, dict):

            raise ValueError(
                "Scenario entry must be an object."
            )

        required_fields = {
            "scenario_id",
            "name",
            "description",
            "intensities",
        }

        missing = (
            required_fields - entry.keys()
        )

        if missing:

            raise ValueError(
                f"Missing fields: {sorted(missing)}"
            )

        if not isinstance(
            entry["intensities"],
            list,
        ):

            raise ValueError(
                "Intensities must be a list."
            )

        for value in entry["intensities"]:

            if type(value) not in (int, float):

                raise ValueError(
                    "Intensity must be numeric."
                )

        scenario = ScenarioDefinition(
            scenario_id=entry["scenario_id"],
            name=entry["name"],
            description=entry["description"],
            hazard_type=hazard_type,
            intensities=tuple(
                entry["intensities"]
            ),
        )

        if scenario.scenario_id in scenarios:

            raise ValueError(
                "Duplicate scenario ID: "
                + scenario.scenario_id
            )

        scenarios[scenario.scenario_id] = (
            scenario
        )

    return scenarios


def get_scenario(
    scenario_id,
    path=DEFAULT_SCENARIO_PATH,
):

    scenarios = load_scenarios(path)

    if scenario_id not in scenarios:

        raise KeyError(
            f"Unknown scenario: {scenario_id}"
        )

    return scenarios[scenario_id]


def main():

    scenarios = load_scenarios()

    print("=" * 65)
    print("SYNTHETIC SCENARIO LOADER")
    print("=" * 65)

    print(
        "Configuration:",
        DEFAULT_SCENARIO_PATH,
    )

    print(
        "Loaded scenarios:",
        len(scenarios),
    )

    total_frames = 0

    for scenario in scenarios.values():

        timeline = (
            scenario.create_timeline()
        )

        total_frames += (
            timeline.number_of_steps
        )

        print("\n" + "-" * 65)

        print(json.dumps(
            scenario.summary(),
            indent=4,
        ))

        print(
            "Intensities:",
            scenario.intensities,
        )

    print("\nTotal frames:", total_frames)

    print(
        "Scenario loader: PASSED"
    )


if __name__ == "__main__":
    main()