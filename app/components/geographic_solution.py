import folium
import streamlit as st

from app.components.map_view import get_edge_coordinates

from src.heuristics import haversine_distance
from src.spatial_risk_field import SpatialRiskField
from src.optimization_model import load_optimization_config
from src.risk_assignment import apply_risk_snapshot
from src.dijkstra import dijkstra_search


def nearest_node(graph, point):

    return min(
        graph.nodes,
        key=lambda node: haversine_distance(
            point[0],
            point[1],
            float(graph.nodes[node]["y"]),
            float(graph.nodes[node]["x"]),
        ),
    )


def add_geographic_solution(
    road_map,
    graph,
    first_point,
    second_point,
    hazard_center,
    hazard_type,
    radius_m,
    intensity,
):

    if (
        first_point is None
        or second_point is None
        or hazard_center is None
    ):
        return

    source = nearest_node(graph, first_point)
    target = nearest_node(graph, second_point)

    if source == target:

        st.info(
            "Farkli iki yol dugumu seciniz."
        )

        return

    config = load_optimization_config()

    field = SpatialRiskField(
        latitude=hazard_center[0],
        longitude=hazard_center[1],
        radius_m=radius_m,
        flood_shape=2.0,
    )

    risks = {}

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coordinates = get_edge_coordinates(
            graph, u, v, data
        )

        first = coordinates[0]
        last = coordinates[-1]

        risks[(u, v, key)] = field.evaluate(
            latitude=(first[0] + last[0]) / 2,
            longitude=(first[1] + last[1]) / 2,
            hazard_type=hazard_type,
            intensity=intensity,
        )

    snapshot = apply_risk_snapshot(
        graph,
        config,
        edge_risks=risks,
    )

    result = dijkstra_search(
        snapshot,
        source,
        target,
    )

    if not result.found:

        st.warning(
            "Bu akademik senaryoda uygun cozum bulunamadi."
        )

        return

    layer = folium.FeatureGroup(
        name="Akademik Model Cozumu",
        show=True,
    )

    geometry = []

    for u, v, key in result.edge_path:

        data = snapshot.edges[u, v, key]

        coordinates = get_edge_coordinates(
            snapshot, u, v, data
        )

        geometry.append(coordinates)

    folium.PolyLine(
        locations=geometry,
        color="#ffffff",
        weight=9,
        opacity=0.9,
        interactive=False,
    ).add_to(layer)

    folium.PolyLine(
        locations=geometry,
        color="#a855f7",
        weight=6,
        opacity=1.0,
        tooltip="Sentetik senaryo - matematiksel model",
    ).add_to(layer)

    layer.add_to(road_map)

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Model Mesafesi",
        f"{result.total_distance_m:.2f} m",
    )

    col2.metric(
        "Amac Degeri",
        f"{result.total_combined_cost:.4f}",
    )

    col3.metric(
        "Arama Suresi",
        f"{result.runtime_ms:.3f} ms",
    )
from dataclasses import replace

import folium
import streamlit as st

from app.components.map_view import get_edge_coordinates

from src.heuristics import haversine_distance
from src.heuristic_cache import GeographicCache
from src.spatial_risk_field import SpatialRiskField
from src.optimization_model import load_optimization_config
from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.route_evaluator import evaluate_route

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy
from src.feasibility_selection import choose_feasible_solution
from src.multi_scenario_loader import load_all_scenarios


def render_geographic_controls(scenario_id, step):

    c1, c2, c3 = st.columns(3)

    algorithm = c1.selectbox(
        "Algoritma",
        ["Dijkstra", "A*"],
        key="geo_algorithm",
    )

    policy = c2.selectbox(
        "Karar Politikası",
        ["Always Best", "Threshold Based"],
        key="geo_policy",
    )

    risk_weight = c3.slider(
        "Risk Ağırlığı (%)",
        0, 100, 60, 5,
        key="geo_risk_weight",
    )

    threshold = st.slider(
        "İyileşme Eşiği (%)",
        0, 20, 5,
        disabled=policy == "Always Best",
        key="geo_threshold",
    )

    st.caption(
        f"Mesafe ağırlığı: %{100-risk_weight} | "
        f"Risk ağırlığı: %{risk_weight}"
    )

    return {
        "scenario_id": scenario_id,
        "step": step,
        "algorithm": algorithm,
        "policy": policy,
        "risk_weight": risk_weight / 100,
        "threshold": threshold / 100,
    }


def nearest_node(graph, point):

    return min(
        graph.nodes,
        key=lambda node: haversine_distance(
            point[0],
            point[1],
            float(graph.nodes[node]["y"]),
            float(graph.nodes[node]["x"]),
        ),
    )


def add_geographic_solution(
    road_map,
    graph,
    first_point,
    second_point,
    hazard_center,
    hazard_type,
    radius_m,
    intensity,
    settings=None,
):

    if (
        first_point is None
        or second_point is None
        or hazard_center is None
    ):
        return

    source = nearest_node(graph, first_point)
    target = nearest_node(graph, second_point)

    if source == target:
        st.info("Farklı iki yol düğümü seçiniz.")
        return

    settings = settings or {}

    risk_weight = settings.get("risk_weight", 0.6)
    algorithm = settings.get("algorithm", "Dijkstra")
    policy_name = settings.get("policy", "Always Best")
    threshold = settings.get("threshold", 0.05)

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    policy = (
        SelectionPolicy.THRESHOLD_BASED
        if policy_name == "Threshold Based"
        else SelectionPolicy.ALWAYS_BEST
    )

    policy_config = PolicyConfig(
        improvement_threshold=threshold,
    )

    field = SpatialRiskField(
        latitude=hazard_center[0],
        longitude=hazard_center[1],
        radius_m=radius_m,
        flood_shape=2.0,
    )

    samples = {}

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coords = get_edge_coordinates(
            graph, u, v, data
        )

        first = coords[0]
        last = coords[-1]

        samples[(u, v, key)] = (
            (first[0] + last[0]) / 2,
            (first[1] + last[1]) / 2,
        )

    scenario_id = settings.get("scenario_id")

    if scenario_id:

        scenario = load_all_scenarios()[scenario_id]

        timeline = scenario.create_timeline()

        intensities = [
            timeline.frame_at(i).intensity
            for i in range(settings["step"] + 1)
        ]

    else:
        intensities = [intensity]

    cache = (
        GeographicCache(graph)
        if algorithm == "A*"
        else None
    )

    selected_path = None
    switches = 0
    forced_switches = 0

    for current_intensity in intensities:

        risks = {
            edge: field.evaluate(
                latitude=point[0],
                longitude=point[1],
                hazard_type=hazard_type,
                intensity=current_intensity,
            )

            for edge, point in samples.items()
        }

        snapshot = apply_risk_snapshot(
            graph,
            config,
            edge_risks=risks,
        )

        if algorithm == "A*":

            result = astar_search(
                snapshot,
                source,
                target,
                geographic_cache=cache,
            )

        else:

            result = dijkstra_search(
                snapshot,
                source,
                target,
            )

        candidate = (
            tuple(result.edge_path)
            if result.found
            else None
        )

        previous_path = selected_path

        previous_cost = None

        if previous_path is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                previous_path,
            )

            if evaluation.valid and evaluation.feasible:
                previous_cost = evaluation.total_combined_cost

        candidates = {
            "candidate": (
                result.total_combined_cost
                if result.found else None
            ),
            "previous": previous_cost,
        }

        decision = choose_feasible_solution(
            candidates,
            previous_solution=(
                "previous"
                if previous_path is not None
                else None
            ),
            policy=policy,
            config=policy_config,
        )

        if decision.selected_solution == "candidate":
            selected_path = candidate

        elif decision.selected_solution == "previous":
            selected_path = previous_path

        else:
            selected_path = None

        if (
            previous_path is not None
            and selected_path is not None
            and previous_path != selected_path
        ):

            switches += 1

            if previous_cost is None:
                forced_switches += 1

    if selected_path is None:

        st.warning(
            "Bu akademik senaryoda uygun çözüm bulunamadı."
        )

        return

    evaluation = evaluate_route(
        snapshot,
        source,
        target,
        selected_path,
    )

    assert evaluation.valid
    assert evaluation.feasible

    layer = folium.FeatureGroup(
        name="Akademik Model Çözümü",
        show=True,
    )

    geometry = [
        get_edge_coordinates(
            snapshot,
            u,
            v,
            snapshot.edges[u, v, key],
        )
        for u, v, key in selected_path
    ]

    folium.PolyLine(
        locations=geometry,
        color="#ffffff",
        weight=9,
        opacity=0.9,
        interactive=False,
    ).add_to(layer)

    folium.PolyLine(
        locations=geometry,
        color="#a855f7",
        weight=6,
        opacity=1.0,
        tooltip="Akademik model çözümü",
    ).add_to(layer)

    layer.add_to(road_map)

    gap = max(
        0.0,
        evaluation.total_combined_cost
        - result.total_combined_cost,
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Model Mesafesi",
        f"{evaluation.total_distance_m:.2f} m",
    )

    c2.metric(
        "Amaç Değeri",
        f"{evaluation.total_combined_cost:.4f}",
    )

    c3.metric(
        "Arama Süresi",
        f"{result.runtime_ms:.3f} ms",
    )

    c4.metric(
        "Çözüm Değişimi",
        switches,
    )

    st.caption(
        f"Zorunlu değişim: {forced_switches} | "
        f"Optimalite farkı: {gap:.6f}"
    )
from dataclasses import replace

import folium
import streamlit as st

from app.components.map_view import get_edge_coordinates

from src.heuristics import haversine_distance
from src.heuristic_cache import GeographicCache
from src.spatial_risk_field import SpatialRiskField
from src.optimization_model import load_optimization_config
from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.route_evaluator import evaluate_route

from src.decision_policy import PolicyConfig
from src.solution_selection import SelectionPolicy
from src.feasibility_selection import choose_feasible_solution
from src.multi_scenario_loader import load_all_scenarios


def render_geographic_controls(scenario_id, step):

    c1, c2, c3 = st.columns(3)

    algorithm = c1.selectbox(
        "Algoritma",
        ["Dijkstra", "A*"],
        key="geo_algorithm",
    )

    policy = c2.selectbox(
        "Karar Politikası",
        ["Always Best", "Threshold Based"],
        key="geo_policy",
    )

    risk_weight = c3.slider(
        "Risk Ağırlığı (%)",
        0, 100, 60, 5,
        key="geo_risk_weight",
    )

    threshold = st.slider(
        "İyileşme Eşiği (%)",
        0, 20, 5,
        disabled=policy == "Always Best",
        key="geo_threshold",
    )

    st.caption(
        f"Mesafe ağırlığı: %{100-risk_weight} | "
        f"Risk ağırlığı: %{risk_weight}"
    )

    return {
        "scenario_id": scenario_id,
        "step": step,
        "algorithm": algorithm,
        "policy": policy,
        "risk_weight": risk_weight / 100,
        "threshold": threshold / 100,
    }


def nearest_node(graph, point):

    return min(
        graph.nodes,
        key=lambda node: haversine_distance(
            point[0],
            point[1],
            float(graph.nodes[node]["y"]),
            float(graph.nodes[node]["x"]),
        ),
    )


def add_geographic_solution(
    road_map,
    graph,
    first_point,
    second_point,
    hazard_center,
    hazard_type,
    radius_m,
    intensity,
    settings=None,
):

    if (
        first_point is None
        or second_point is None
        or hazard_center is None
    ):
        return

    source = nearest_node(graph, first_point)
    target = nearest_node(graph, second_point)

    if source == target:
        st.info("Farklı iki yol düğümü seçiniz.")
        return

    settings = settings or {}

    risk_weight = settings.get("risk_weight", 0.6)
    algorithm = settings.get("algorithm", "Dijkstra")
    policy_name = settings.get("policy", "Always Best")
    threshold = settings.get("threshold", 0.05)

    config = replace(
        load_optimization_config(),
        distance_weight=1.0 - risk_weight,
        risk_weight=risk_weight,
    )

    policy = (
        SelectionPolicy.THRESHOLD_BASED
        if policy_name == "Threshold Based"
        else SelectionPolicy.ALWAYS_BEST
    )

    policy_config = PolicyConfig(
        improvement_threshold=threshold,
    )

    field = SpatialRiskField(
        latitude=hazard_center[0],
        longitude=hazard_center[1],
        radius_m=radius_m,
        flood_shape=2.0,
    )

    samples = {}

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coords = get_edge_coordinates(
            graph, u, v, data
        )

        first = coords[0]
        last = coords[-1]

        samples[(u, v, key)] = (
            (first[0] + last[0]) / 2,
            (first[1] + last[1]) / 2,
        )

    scenario_id = settings.get("scenario_id")

    if scenario_id:

        scenario = load_all_scenarios()[scenario_id]

        timeline = scenario.create_timeline()

        intensities = [
            timeline.frame_at(i).intensity
            for i in range(settings["step"] + 1)
        ]

    else:
        intensities = [intensity]

    cache = (
        GeographicCache(graph)
        if algorithm == "A*"
        else None
    )

    selected_path = None
    switches = 0
    forced_switches = 0

    for current_intensity in intensities:

        risks = {
            edge: field.evaluate(
                latitude=point[0],
                longitude=point[1],
                hazard_type=hazard_type,
                intensity=current_intensity,
            )

            for edge, point in samples.items()
        }

        snapshot = apply_risk_snapshot(
            graph,
            config,
            edge_risks=risks,
        )

        if algorithm == "A*":

            result = astar_search(
                snapshot,
                source,
                target,
                geographic_cache=cache,
            )

        else:

            result = dijkstra_search(
                snapshot,
                source,
                target,
            )

        candidate = (
            tuple(result.edge_path)
            if result.found
            else None
        )

        previous_path = selected_path

        previous_cost = None

        if previous_path is not None:

            evaluation = evaluate_route(
                snapshot,
                source,
                target,
                previous_path,
            )

            if evaluation.valid and evaluation.feasible:
                previous_cost = evaluation.total_combined_cost

        candidates = {
            "candidate": (
                result.total_combined_cost
                if result.found else None
            ),
            "previous": previous_cost,
        }

        decision = choose_feasible_solution(
            candidates,
            previous_solution=(
                "previous"
                if previous_path is not None
                else None
            ),
            policy=policy,
            config=policy_config,
        )

        if decision.selected_solution == "candidate":
            selected_path = candidate

        elif decision.selected_solution == "previous":
            selected_path = previous_path

        else:
            selected_path = None

        if (
            previous_path is not None
            and selected_path is not None
            and previous_path != selected_path
        ):

            switches += 1

            if previous_cost is None:
                forced_switches += 1

    if selected_path is None:

        st.warning(
            "Bu akademik senaryoda uygun çözüm bulunamadı."
        )

        return

    evaluation = evaluate_route(
        snapshot,
        source,
        target,
        selected_path,
    )

    assert evaluation.valid
    assert evaluation.feasible

    layer = folium.FeatureGroup(
        name="Akademik Model Çözümü",
        show=True,
    )

    geometry = [
        get_edge_coordinates(
            snapshot,
            u,
            v,
            snapshot.edges[u, v, key],
        )
        for u, v, key in selected_path
    ]

    folium.PolyLine(
        locations=geometry,
        color="#ffffff",
        weight=9,
        opacity=0.9,
        interactive=False,
    ).add_to(layer)

    folium.PolyLine(
        locations=geometry,
        color="#a855f7",
        weight=6,
        opacity=1.0,
        tooltip="Akademik model çözümü",
    ).add_to(layer)

    layer.add_to(road_map)

    gap = max(
        0.0,
        evaluation.total_combined_cost
        - result.total_combined_cost,
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Model Mesafesi",
        f"{evaluation.total_distance_m:.2f} m",
    )

    c2.metric(
        "Amaç Değeri",
        f"{evaluation.total_combined_cost:.4f}",
    )

    c3.metric(
        "Arama Süresi",
        f"{result.runtime_ms:.3f} ms",
    )

    c4.metric(
        "Çözüm Değişimi",
        switches,
    )

    st.caption(
        f"Zorunlu değişim: {forced_switches} | "
        f"Optimalite farkı: {gap:.6f}"
    )
