from dataclasses import dataclass

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
)

from src.alternative_risk_model import (
    PowerRiskParameters,
    calculate_power_risk,
)


@dataclass(frozen=True)
class MultiHazardConfig:

    radius_m: float = 300.0
    flood_shape: float = 2.0

    def __post_init__(self):

        RiskParameters(
            radius_m=self.radius_m,
            intensity=0.0,
        )

        PowerRiskParameters(
            radius_m=self.radius_m,
            intensity=0.0,
            shape=self.flood_shape,
        )


class MultiHazardEngine:

    def __init__(self, config=None):

        self.config = (
            config
            if config is not None
            else MultiHazardConfig()
        )

        if not isinstance(
            self.config, MultiHazardConfig
        ):
            raise TypeError(
                "Expected MultiHazardConfig."
            )

    def evaluate_risk(
        self,
        hazard_type,
        distance_m,
        intensity,
    ):

        if hazard_type == "synthetic_fire":

            parameters = RiskParameters(
                radius_m=self.config.radius_m,
                intensity=intensity,
            )

            return calculate_spatial_risk(
                distance_m,
                parameters,
            )

        if hazard_type == "synthetic_flood":

            parameters = PowerRiskParameters(
                radius_m=self.config.radius_m,
                intensity=intensity,
                shape=self.config.flood_shape,
            )

            return calculate_power_risk(
                distance_m,
                parameters,
            )

        raise ValueError(
            f"Unsupported hazard: {hazard_type}"
        )

    def evaluate_frame(
        self,
        scenario,
        step,
        sample_distances,
    ):

        timeline = scenario.create_timeline()
        frame = timeline.frame_at(step)

        model_name = {
            "synthetic_fire": "linear",
            "synthetic_flood": "power",
        }

        if scenario.hazard_type not in model_name:

            raise ValueError(
                "Unsupported scenario hazard."
            )

        values = {
            sample_id: self.evaluate_risk(
                scenario.hazard_type,
                distance,
                frame.intensity,
            )
            for sample_id, distance
            in sample_distances.items()
        }

        return {
            "scenario_id": scenario.scenario_id,
            "hazard_type": scenario.hazard_type,
            "model_name": model_name[
                scenario.hazard_type
            ],
            "step": frame.step,
            "intensity": frame.intensity,
            "risk_values": values,
            "simulation_only": True,
        }

    def iter_frames(
        self,
        scenario,
        sample_distances,
    ):

        timeline = scenario.create_timeline()

        for frame in timeline.frames():

            yield self.evaluate_frame(
                scenario,
                frame.step,
                sample_distances,
            )