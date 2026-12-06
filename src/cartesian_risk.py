import math

from src.simulation_network import get_edge_midpoints

from src.multi_hazard_engine import (
    MultiHazardConfig,
    MultiHazardEngine,
)


def calculate_cartesian_risks(
    graph,
    hazard_type,
    center_x,
    center_y,
    radius,
    intensity,
):

    if (
        graph.graph.get("coordinate_system")
        != "synthetic_cartesian"
    ):
        raise ValueError("Expected synthetic network.")

    if not all(
        math.isfinite(value)
        for value in (center_x, center_y, radius, intensity)
    ):
        raise ValueError("Invalid parameters.")

    if radius <= 0:
        raise ValueError("Invalid radius.")

    if not 0 <= intensity <= 1:
        raise ValueError("Invalid intensity.")

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=radius,
            flood_shape=2.0,
        )
    )

    midpoints = get_edge_midpoints(graph)

    risks = {}

    for edge, (x, y) in midpoints.items():

        distance = math.hypot(
            x - center_x,
            y - center_y,
        )

        risks[edge] = engine.evaluate_risk(
            hazard_type=hazard_type,
            distance_m=distance,
            intensity=intensity,
        )

    return risks