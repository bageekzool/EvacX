# -*- coding: utf-8 -*-

import math

import folium

from src.multi_hazard_engine import (
    MultiHazardConfig,
    MultiHazardEngine,
)


HAZARD_COLORS = {
    "synthetic_fire": "#ef4444",
    "synthetic_flood": "#38bdf8",
}


def create_hazard_layer(
    center,
    hazard_type,
    radius_m,
    intensity,
    zones=12,
):

    if hazard_type not in HAZARD_COLORS:
        raise ValueError("Unsupported hazard type.")

    latitude, longitude = center

    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        raise ValueError("Invalid center.")

    if not math.isfinite(radius_m) or radius_m <= 0:
        raise ValueError("Invalid radius.")

    if not math.isfinite(intensity) or not 0 <= intensity <= 1:
        raise ValueError("Invalid intensity.")

    if type(zones) is not int or not 2 <= zones <= 50:
        raise ValueError("Invalid zone count.")

    layer = folium.FeatureGroup(
        name="Sentetik Afet Alanı",
        show=True,
    )

    statistics = {
        "hazard_type": hazard_type,
        "intensity": intensity,
        "radius_m": radius_m,
        "zone_count": 0,
        "simulation_only": True,
    }

    if intensity == 0:

        return layer, statistics

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=radius_m,
            flood_shape=2.0,
        )
    )

    color = HAZARD_COLORS[hazard_type]

    previous_risk = 0.0
    total_transmission = 1.0

    for index in range(zones, 0, -1):

        outer_radius = (
            radius_m * index / zones
        )

        sample_distance = (
            radius_m * (index - 0.5) / zones
        )

        risk = engine.evaluate_risk(
            hazard_type=hazard_type,
            distance_m=sample_distance,
            intensity=intensity,
        )

        target_opacity = 0.55 * risk

        incremental_opacity = max(
            0.0,
            1.0 - (
                (1.0 - target_opacity)
                / total_transmission
            ),
        )

        folium.Circle(
            location=center,
            radius=outer_radius,
            stroke=False,
            fill=True,
            fill_color=color,
            fill_opacity=incremental_opacity,
            interactive=False,
        ).add_to(layer)

        total_transmission *= (
            1.0 - incremental_opacity
        )

        previous_risk = risk

        statistics["zone_count"] += 1

    folium.Circle(
        location=center,
        radius=radius_m,
        color=color,
        weight=2,
        opacity=0.8,
        dash_array="6 6",
        fill=False,
        interactive=False,
    ).add_to(layer)

    folium.CircleMarker(
        location=center,
        radius=7,
        color="#ffffff",
        weight=2,
        fill=True,
        fill_color=color,
        fill_opacity=1.0,
        tooltip="Sentetik afet merkezi",
    ).add_to(layer)

    statistics["maximum_displayed_risk"] = previous_risk

    return layer, statistics
