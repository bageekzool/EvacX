from src.multi_hazard_engine import (
    MultiHazardConfig,
    MultiHazardEngine,
)

from src.heuristics import haversine_distance

from src.spatial_risk import validate_coordinates


class SpatialRiskField:

    def __init__(
        self,
        latitude,
        longitude,
        radius_m=600.0,
        flood_shape=2.0,
    ):

        validate_coordinates(latitude, longitude)

        self.latitude = float(latitude)
        self.longitude = float(longitude)

        self.engine = MultiHazardEngine(
            MultiHazardConfig(
                radius_m=radius_m,
                flood_shape=flood_shape,
            )
        )

    def evaluate(
        self,
        latitude,
        longitude,
        hazard_type,
        intensity,
    ):

        validate_coordinates(latitude, longitude)

        distance = haversine_distance(
            self.latitude,
            self.longitude,
            latitude,
            longitude,
        )

        return self.engine.evaluate_risk(
            hazard_type=hazard_type,
            distance_m=distance,
            intensity=intensity,
        )

    def evaluate_distance(
        self,
        distance_m,
        hazard_type,
        intensity,
    ):

        return self.engine.evaluate_risk(
            hazard_type=hazard_type,
            distance_m=distance_m,
            intensity=intensity,
        )
