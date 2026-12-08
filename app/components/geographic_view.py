import time
# -*- coding: utf-8 -*-

import math

import folium
import streamlit as st

from app.components.stable_map import render_stable_map

from app.components.geographic_solution import (
    add_geographic_solution,
    render_geographic_controls,
)

from app.components.geographic_risk_layer import create_geographic_risk_layer

from app.components.geographic_hazard import create_hazard_layer
from src.multi_scenario_loader import load_all_scenarios

from app.components.map_view import (
    load_reference_graph,
    create_reference_map,
    get_graph_bounds,
    get_carto_api_key,
    CARTO_MODE,
    OSM_MODE,
)


def validate_map_point(latitude, longitude, bounds):

    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
    ):
        return False

    return (
        bounds[0][0] <= latitude <= bounds[1][0]
        and bounds[0][1] <= longitude <= bounds[1][1]
    )


def create_geographic_figure(
    graph,
    mode,
    api_key=None,
    first_point=None,
    second_point=None,
    hazard_center=None,
    hazard_type="synthetic_fire",
    radius_m=600.0,
    intensity=0.0,
    settings=None,
):

    road_map, edge_count = create_reference_map(
        graph=graph,
        mode=mode,
        api_key=api_key,
    )

    if hazard_center is not None and intensity > 0:

        hazard_layer, _ = create_hazard_layer(
            center=hazard_center,
            hazard_type=hazard_type,
            radius_m=radius_m,
            intensity=intensity,
        )

        hazard_layer.add_to(road_map)

    if hazard_center is not None:

        display_layer, _ = create_geographic_risk_layer(
            graph=graph,
            center=hazard_center,
            hazard_type=hazard_type,
            radius_m=radius_m,
            intensity=intensity,
        )

        display_layer.add_to(road_map)

    add_geographic_solution(
        road_map=road_map,
        graph=graph,
        first_point=first_point,
        second_point=second_point,
        hazard_center=hazard_center,
        hazard_type=hazard_type,
        radius_m=radius_m,
        intensity=intensity,
        settings=settings,
    )

    if first_point is not None:

        folium.CircleMarker(
            location=first_point,
            radius=8,
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color="#22c55e",
            fill_opacity=1.0,
            tooltip="Referans Noktası A",
        ).add_to(road_map)

    if second_point is not None:

        folium.CircleMarker(
            location=second_point,
            radius=8,
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color="#3b82f6",
            fill_opacity=1.0,
            tooltip="Referans Noktası B",
        ).add_to(road_map)

    for name, child in list(road_map._children.items()):

        if isinstance(child, folium.LayerControl):
            del road_map._children[name]

    folium.LayerControl(
        position="topright",
        collapsed=True,
    ).add_to(road_map)

    return road_map, edge_count


def render_geographic_view():

    graph = load_reference_graph()

    bounds = get_graph_bounds(graph)

    api_key = get_carto_api_key()

    scenarios = load_all_scenarios()

    labels = {
        "fire_increasing_v1": "Yangın - Artan Risk",
        "fire_recovery_v1": "Yangın - İyileşen Risk",
        "fire_fluctuating_v1": "Yangın - Dalgalanan Risk",
        "flood_increasing_v1": "Sel - Artan Risk",
        "flood_recovery_v1": "Sel - İyileşen Risk",
        "flood_fluctuating_v1": "Sel - Dalgalanan Risk",
    }

    a, b = st.columns(2)

    scenario_id = a.selectbox(
        "Afet Senaryosu",
        list(scenarios),
        format_func=lambda item: labels.get(item, item),
        key="geo_scenario",
    )

    radius_m = b.slider(
        "Sentetik Etki Alanı (m)",
        min_value=100,
        max_value=2000,
        value=600,
        step=100,
        key="geo_radius",
    )

    scenario = scenarios[scenario_id]

    timeline = scenario.create_timeline()

    step = st.slider(
        "Zaman Adımı",
        min_value=0,
        max_value=timeline.last_step,
        value=0,
        key="geo_time_step",
    )

    frame = timeline.frame_at(step)

    intensity = frame.intensity

    hazard_center = (
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    )

    st.caption(
        f"T{step} | Risk Şiddeti: {intensity:.2f}"
    )

    defaults = {
        "geo_first_point": None,
        "geo_second_point": None,
        "geo_revision": 0,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value

    a, b = st.columns([3, 1])

    mode = a.radio(
        "Harita Türü",
        [CARTO_MODE, OSM_MODE],
        index=0 if api_key else 1,
        horizontal=True,
        key="geographic_map_mode",
    )

    if b.button(
        "Seçimi Temizle",
        key="geographic_reset",
    ):

        st.session_state.geo_first_point = None
        st.session_state.geo_second_point = None
        st.session_state.geo_revision += 1

    if mode == CARTO_MODE and not api_key:

        st.warning(
            "CARTO anahtarı bulunamadı. "
            "OpenStreetMap kullanılıyor."
        )

        mode = OSM_MODE

    first_point = st.session_state.geo_first_point
    second_point = st.session_state.geo_second_point

    if first_point is None:

        st.info("Haritada ba\u015flang\u0131\u00e7 noktasını seçiniz.")

    elif second_point is None:

        st.info("Haritada hedef noktasını seçiniz.")

    else:

        st.success("İki referans noktası seçildi.")

    with st.expander("Model Ayarlar\u0131", expanded=False):
        with st.form("evacx_model_settings"):
            settings = render_geographic_controls(scenario_id, step)
            st.form_submit_button("Ayarlar\u0131 Uygula")

    render_started = time.perf_counter()
    road_map, edge_count = create_geographic_figure(
        graph=graph,
        mode=mode,
        api_key=api_key,
        first_point=first_point,
        second_point=second_point,
        hazard_center=hazard_center,
        hazard_type=scenario.hazard_type,
        radius_m=radius_m,
        intensity=intensity,
        settings=settings,
    )

    print(f"EVACX_RENDER_TIMING: {(time.perf_counter() - render_started) * 1000:.2f} ms", flush=True)

    event = render_stable_map(
        road_map,
        height=650,
        use_container_width=True,
        returned_objects=["last_clicked"],
        key=(
            "geographic_view_"
            + mode
            + "_"
            + str(st.session_state.geo_revision)
            + "_"
            + str(scenario_id)
            + "_"
            + str(step)
            + "_"
            + str(radius_m)
        ),
    )

    clicked = event.get("last_clicked")

    if clicked and second_point is None:

        latitude = float(clicked["lat"])
        longitude = float(clicked["lng"])

        if validate_map_point(
            latitude,
            longitude,
            bounds,
        ):

            point = (latitude, longitude)

            changed = False

            if first_point is None:

                st.session_state.geo_first_point = point
                changed = True

            elif point != first_point:

                st.session_state.geo_second_point = point
                changed = True

            if changed:

                st.session_state.geo_revision += 1
                st.rerun()

        else:

            st.warning(
                "Seçilen konum veri sınırları dışında."
            )

    st.caption(
        f"Kırşehir V2 | "
        f"{graph.number_of_nodes():,} düğüm | "
        f"{edge_count:,} yönlü kenar"
    )

    st.caption(
        "Akademik coğrafi görselleştirme. "
        "Gerçek afet veya tahliye yönlendirmesi değildir."
    )

    return first_point, second_point
