# -*- coding: utf-8 -*-

import math

import folium

from app.components.map_view import get_edge_coordinates

from src.multi_hazard_engine import (
    MultiHazardConfig,
    MultiHazardEngine,
)

from src.heuristics import haversine_distance


COLORS = {
    "normal": "#64748b",
    "low": "#eab308",
    "medium": "#f97316",
    "high": "#ef4444",
    "critical": "#991b1b",
}


def classify_display_value(value):

    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Invalid display value.")

    if value == 0:
        return "normal"

    if value <= 0.3:
        return "low"

    if value <= 0.6:
        return "medium"

    if value <= 0.8:
        return "high"

    return "critical"


def create_geographic_risk_layer(
    graph,
    center,
    hazard_type,
    radius_m,
    intensity,
):

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=radius_m,
            flood_shape=2.0,
        )
    )

    groups = {
        name: []
        for name in COLORS
    }

    counts = {
        name: 0
        for name in COLORS
    }

    # Illustrative geographic overlay only.
    # This does not modify graph costs or road availability.

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coordinates = get_edge_coordinates(
            graph, u, v, data
        )

        first = coordinates[0]
        last = coordinates[-1]

        latitude = (first[0] + last[0]) / 2
        longitude = (first[1] + last[1]) / 2

        distance = haversine_distance(
            center[0],
            center[1],
            latitude,
            longitude,
        )

        value = engine.evaluate_risk(
            hazard_type=hazard_type,
            distance_m=distance,
            intensity=intensity,
        )

        category = classify_display_value(value)

        groups[category].append(coordinates)
        counts[category] += 1

    layer = folium.FeatureGroup(
        name="Sentetik Model Görselleştirmesi",
        show=True,
    )

    for category, coordinates in groups.items():

        if not coordinates:
            continue

        folium.PolyLine(
            locations=coordinates,
            color=COLORS[category],
            weight=(
                1.5
                if category == "normal"
                else 3.0
            ),
            opacity=0.9,
            interactive=False,
        ).add_to(layer)

    return layer, counts
