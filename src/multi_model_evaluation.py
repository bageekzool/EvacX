import math

from dataclasses import dataclass

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
    validate_nonnegative,
)

from src.alternative_risk_model import (
    PowerRiskParameters,
    calculate_power_risk,
)

from src.scenario_loader import ScenarioDefinition

from src.multi_scenario_loader import (
    SUPPORTED_HAZARDS,
)


@dataclass(frozen=True)
class ModelEvaluationConfig:

    radius_m: float = 300.0

    flood_shape: float = 2.0

    def __post_init__(self):

        parameters = PowerRiskParameters(
            radius_m=self.radius_m,
            intensity=1.0,
            shape=self.flood_shape,
        )

        object.__setattr__(
            self,
            "radius_m",
            parameters.radius_m,
        )

        object.__setattr__(
            self,
            "flood_shape",
            parameters.shape,
        )


@dataclass(frozen=True)
class ModelEvaluationFrame:

    scenario_id: str

    hazard_type: str

    step: int

    intensity: float

    model_name: str

    shape: float

    distances_m: tuple

    risk_values: tuple

    def to_record(self):

        return {
            "scenario_id": self.scenario_id,

            "hazard_type": self.hazard_type,

            "step": self.step,

            "intensity": self.intensity,

            "model_name": self.model_name,

            "shape": self.shape,

            "number_of_samples":
                len(self.risk_values),

            "minimum_risk":
                min(self.risk_values),

            "maximum_risk":
                max(self.risk_values),

            "mean_risk":
                math.fsum(self.risk_values)
                / len(self.risk_values),

            "positive_samples":
                sum(
                    value > 0
                    for value in self.risk_values
                ),

            "simulation_only": True,
        }


class MultiModelEvaluationEngine:

    def __init__(
        self,
        distances_m,
        config=None,
    ):

        if config is None:

            config = ModelEvaluationConfig()

        if not isinstance(
            config,
            ModelEvaluationConfig,
        ):

            raise TypeError(
                "Expected ModelEvaluationConfig."
            )

        distances = tuple(
            validate_nonnegative(
                value,
                "Distance",
            )

            for value in distances_m
        )

        if not distances:

            raise ValueError(
                "At least one sample is required."
            )

        self.distances_m = distances

        self.config = config

    def evaluate_frame(
        self,
        scenario,
        step,
    ):

        if not isinstance(
            scenario,
            ScenarioDefinition,
        ):

            raise TypeError(
                "Expected ScenarioDefinition."
            )

        if scenario.hazard_type not in SUPPORTED_HAZARDS:

            raise ValueError(
                f"Unsupported hazard type: "
                f"{scenario.hazard_type}"
            )

        timeline = scenario.create_timeline()

        frame = timeline.frame_at(step)

        intensity = frame.intensity

        if scenario.hazard_type == "synthetic_fire":

            model_name = "linear"

            shape = 1.0

            parameters = RiskParameters(
                radius_m=self.config.radius_m,
                intensity=intensity,
            )

            risks = tuple(
                calculate_spatial_risk(
                    distance,
                    parameters,
                )

                for distance in self.distances_m
            )

        else:

            model_name = "power"

            shape = self.config.flood_shape

            parameters = PowerRiskParameters(
                radius_m=self.config.radius_m,
                intensity=intensity,
                shape=shape,
            )

            risks = tuple(
                calculate_power_risk(
                    distance,
                    parameters,
                )

                for distance in self.distances_m
            )

        return ModelEvaluationFrame(
            scenario_id=scenario.scenario_id,

            hazard_type=scenario.hazard_type,

            step=step,

            intensity=intensity,

            model_name=model_name,

            shape=shape,

            distances_m=self.distances_m,

            risk_values=risks,
        )

    def iter_frames(self, scenario):

        if not isinstance(
            scenario,
            ScenarioDefinition,
        ):

            raise TypeError(
                "Expected ScenarioDefinition."
            )

        timeline = scenario.create_timeline()

        for step in range(
            timeline.number_of_steps
        ):

            yield self.evaluate_frame(
                scenario,
                step,
            )

    def evaluate_scenario(self, scenario):

        return tuple(
            self.iter_frames(scenario)
        )