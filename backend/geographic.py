from functools import lru_cache

from fastapi import APIRouter, HTTPException, Query

from app.components.map_view import (
    load_reference_graph,
    get_graph_bounds,
    get_edge_coordinates,
)

from app.components.geographic_risk_layer import (
    classify_display_value,
)

from src.spatial_risk_field import SpatialRiskField
from src.multi_scenario_loader import load_all_scenarios


router = APIRouter(
    prefix="/api/geographic",
    tags=["Geographic Study"],
)


@lru_cache(maxsize=1)
def network_data():

    graph = load_reference_graph()

    bounds = get_graph_bounds(graph)

    center = [
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    ]

    geometry = []

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):
        coordinates = get_edge_coordinates(
            graph, u, v, data
        )

        geometry.append(coordinates)

    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "bounds": bounds,
        "center": center,
        "geometry": geometry,
        "simulation_only": True,
    }


@router.get("/network")
def network():

    return network_data()


@router.get("/risk-study")
def risk_study(
    scenario_id: str = "fire_increasing_v1",
    radius: float = Query(600, ge=100, le=2000),
):

    scenarios = load_all_scenarios()

    if scenario_id not in scenarios:
        raise HTTPException(
            status_code=400,
            detail="Unknown scenario",
        )

    scenario = scenarios[scenario_id]

    data = network_data()

    center = data["center"]

    field = SpatialRiskField(
        latitude=center[0],
        longitude=center[1],
        radius_m=radius,
        flood_shape=2.0,
    )

    samples = [
        (
            (edge[0][0] + edge[-1][0]) / 2,
            (edge[0][1] + edge[-1][1]) / 2,
        )
        for edge in data["geometry"]
    ]

    frames = []

    for frame in scenario.create_timeline().frames():

        categories = []

        counts = {
            "normal": 0,
            "low": 0,
            "medium": 0,
            "high": 0,
            "critical": 0,
        }

        for latitude, longitude in samples:

            value = field.evaluate(
                latitude=latitude,
                longitude=longitude,
                hazard_type=scenario.hazard_type,
                intensity=frame.intensity,
            )

            category = classify_display_value(value)

            categories.append(category)

            counts[category] += 1

        assert sum(counts.values()) == data["edges"]

        frames.append({
            "step": frame.step,
            "intensity": frame.intensity,
            "categories": categories,
            "counts": counts,
        })

    return {
        "scenario_id": scenario_id,
        "radius": radius,
        "frames": frames,
        "simulation_only": True,
        "live_disaster_data": False,
    }
