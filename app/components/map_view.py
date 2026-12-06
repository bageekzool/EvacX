# -*- coding: utf-8 -*-

from pathlib import Path
from urllib.parse import quote
import math

import folium
import networkx as nx
import plotly.graph_objects as go
import streamlit as st

from streamlit_folium import st_folium
from src.graph_costs import load_enriched_graph


ROOT = Path(__file__).resolve().parents[2]

GRAPH_PATH = (
    ROOT
    / "data"
    / "processed"
    / "kirsehir_city_v2_baseline.graphml"
)

CARTO_MODE = "CARTO Dark Matter"
OSM_MODE = "OpenStreetMap"
LOCAL_MODE = "Yerel 2D Yol Ağı"

BACKGROUND = "#0b1220"
PRIMARY = "#2dd4bf"
GRID_COLOR = "#1e293b"


# =====================================================
# API CONFIGURATION
# =====================================================

def get_carto_api_key():

    try:
        key = st.secrets["carto"]["api_key"]

    except (KeyError, FileNotFoundError):
        return None

    if not isinstance(key, str):
        return None

    key = key.strip()

    if not key or key == "YOUR_API_KEY":
        return None

    return key


def get_carto_tile_url(api_key):

    if not api_key:
        raise ValueError("CARTO API key is missing.")

    encoded_key = quote(api_key, safe="")

    return (
        "https://basemaps.cartocdn.com/"
        "rastertiles/dark_all/"
        "{z}/{x}/{y}.png"
        f"?key={encoded_key}"
    )


# =====================================================
# GRAPH LOADING
# =====================================================

@st.cache_resource(show_spinner=False)
def load_reference_graph():

    if not GRAPH_PATH.is_file():
        raise FileNotFoundError(
            f"GraphML file not found: {GRAPH_PATH}"
        )

    graph = load_enriched_graph(GRAPH_PATH)

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Expected MultiDiGraph.")

    if graph.number_of_nodes() == 0:
        raise ValueError("Empty graph.")

    return graph


# =====================================================
# GEOGRAPHIC UTILITIES
# =====================================================

def get_graph_bounds(graph):

    latitudes = []
    longitudes = []

    for _, data in graph.nodes(data=True):

        latitude = float(data["y"])
        longitude = float(data["x"])

        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180
        ):
            raise ValueError(
                "Invalid geographic coordinates."
            )

        latitudes.append(latitude)
        longitudes.append(longitude)

    return [
        [min(latitudes), min(longitudes)],
        [max(latitudes), max(longitudes)],
    ]


def get_edge_coordinates(graph, u, v, data):

    geometry = data.get("geometry")

    if (
        geometry is not None
        and getattr(
            geometry,
            "geom_type",
            None,
        ) == "LineString"
        and not geometry.is_empty
    ):

        return [
            (float(point[1]), float(point[0]))
            for point in geometry.coords
        ]

    first = graph.nodes[u]
    second = graph.nodes[v]

    return [
        (float(first["y"]), float(first["x"])),
        (float(second["y"]), float(second["x"])),
    ]


# =====================================================
# LOCAL NETWORK DATA
# =====================================================

@st.cache_data(show_spinner=False)
def prepare_local_network():

    graph = load_reference_graph()

    edge_x = []
    edge_y = []
    edge_count = 0

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coordinates = get_edge_coordinates(
            graph, u, v, data
        )

        for latitude, longitude in coordinates:

            edge_x.append(longitude)
            edge_y.append(latitude)

        edge_x.append(None)
        edge_y.append(None)

        edge_count += 1

    node_x = []
    node_y = []
    node_ids = []

    for node, data in graph.nodes(data=True):

        node_x.append(float(data["x"]))
        node_y.append(float(data["y"]))
        node_ids.append(str(node))

    return {
        "edge_x": edge_x,
        "edge_y": edge_y,
        "node_x": node_x,
        "node_y": node_y,
        "node_ids": node_ids,
        "rendered_edges": edge_count,
    }


# =====================================================
# LOCAL 2D VISUALIZATION
# =====================================================

def create_local_figure(show_nodes=False):

    data = prepare_local_network()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["edge_x"],
            y=data["edge_y"],
            mode="lines",
            line=dict(
                color=PRIMARY,
                width=1.5,
            ),
            opacity=0.85,
            name="Yol Ağı",
            hoverinfo="skip",
        )
    )

    if show_nodes:

        fig.add_trace(
            go.Scatter(
                x=data["node_x"],
                y=data["node_y"],
                mode="markers",

                marker=dict(
                    size=4,
                    color="#f8fafc",
                    opacity=0.8,
                ),

                text=data["node_ids"],

                hovertemplate=(
                    "Düğüm: %{text}"
                    "<extra></extra>"
                ),

                name="Düğümler",
            )
        )

    mean_latitude = (
        sum(data["node_y"])
        / len(data["node_y"])
    )

    geographic_ratio = (
        1.0 / math.cos(
            math.radians(mean_latitude)
        )
    )

    fig.update_layout(
        template="plotly_dark",
        height=650,

        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,

        font=dict(
            family="Segoe UI, Arial, sans-serif",
            color="#cbd5e1",
        ),

        dragmode="pan",

        margin=dict(
            l=10,
            r=10,
            t=10,
            b=10,
        ),

        showlegend=show_nodes,

        xaxis=dict(
            showgrid=True,
            gridcolor=GRID_COLOR,
            showticklabels=False,
            zeroline=False,
        ),

        yaxis=dict(
            showgrid=True,
            gridcolor=GRID_COLOR,
            showticklabels=False,
            zeroline=False,
            scaleanchor="x",
            scaleratio=geographic_ratio,
        ),

        uirevision="local_network_v3",
    )

    return fig


# =====================================================
# GEOGRAPHIC BASEMAP
# =====================================================

def create_reference_map(
    graph,
    mode=OSM_MODE,
    api_key=None,
):

    bounds = get_graph_bounds(graph)

    center = [
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    ]

    road_map = folium.Map(
        location=center,
        zoom_start=15,
        tiles=None,
        control_scale=True,
        zoom_control=True,
        min_zoom=10,
        max_zoom=19,
        prefer_canvas=True,
    )

    if mode == CARTO_MODE:

        folium.TileLayer(
            tiles=get_carto_tile_url(api_key),

            attr=(
                '&copy; <a href="https://www.openstreetmap.org/copyright">'
                'OpenStreetMap</a> contributors '
                '&copy; <a href="https://carto.com/attributions">'
                'CARTO</a>'
            ),

            name="CARTO Dark Matter",
            overlay=False,
            control=True,
            max_zoom=19,
        ).add_to(road_map)

        road_color = "#2dd4bf"

    elif mode == OSM_MODE:

        folium.TileLayer(
            tiles=(
                "https://tile.openstreetmap.org/"
                "{z}/{x}/{y}.png"
            ),

            attr=(
                '&copy; <a href="https://www.openstreetmap.org/copyright">'
                'OpenStreetMap</a> contributors'
            ),

            name="OpenStreetMap",
            overlay=False,
            control=True,
            max_zoom=19,
        ).add_to(road_map)

        road_color = "#0d9488"

    else:

        raise ValueError(
            "Unsupported basemap."
        )

    network_layer = folium.FeatureGroup(
        name="Kırşehir Yol Ağı",
        show=True,
    )

    coordinates_list = []

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coordinates = get_edge_coordinates(
            graph, u, v, data
        )

        coordinates_list.append(
            coordinates
        )

    folium.PolyLine(
        locations=coordinates_list,
        color=road_color,
        weight=2.5,
        opacity=0.85,
    ).add_to(network_layer)

    network_layer.add_to(road_map)

    folium.LayerControl(
        position="topright",
        collapsed=True,
    ).add_to(road_map)

    folium.LatLngPopup().add_to(road_map)

    road_map.fit_bounds(
        bounds,
        padding=(20, 20),
    )

    return road_map, len(coordinates_list)


# =====================================================
# STREAMLIT MAP COMPONENT
# =====================================================

def render_reference_map():

    st.subheader(
        "Kırşehir Yol Ağı"
    )

    try:

        graph = load_reference_graph()
        api_key = get_carto_api_key()

        a, b, c = st.columns(3)

        a.metric(
            "Düğüm Sayısı",
            graph.number_of_nodes(),
        )

        b.metric(
            "Yönlü Kenar",
            graph.number_of_edges(),
        )

        c.metric(
            "Görselleştirme",
            "2D",
        )

        modes = [
            CARTO_MODE,
            OSM_MODE,
            LOCAL_MODE,
        ]

        default_index = (
            0 if api_key else 2
        )

        mode = st.radio(
            "Harita Türü",
            modes,
            index=default_index,
            horizontal=True,
            key="reference_map_mode_v3",
            label_visibility="collapsed",
        )

        if mode == LOCAL_MODE:

            show_nodes = st.toggle(
                "Düğümleri Göster",
                value=False,
                key="reference_nodes_v3",
            )

            figure = create_local_figure(
                show_nodes=show_nodes
            )

            st.plotly_chart(
                figure,
                use_container_width=True,
                config={
                    "displaylogo": False,
                    "scrollZoom": True,
                },
                key="local_map_v3",
            )

            st.caption(
                "Yerel GraphML verisi. "
                "API anahtarı gerekmez."
            )

        elif mode == CARTO_MODE and not api_key:

            st.warning(
                "CARTO API anahtarı yapılandırılmadı. "
                "OpenStreetMap veya yerel haritayı "
                "kullanabilirsiniz."
            )

        else:

            road_map, edge_count = (
                create_reference_map(
                    graph=graph,
                    mode=mode,
                    api_key=api_key,
                )
            )

            st_folium(
                road_map,
                height=650,
                use_container_width=True,
                returned_objects=[],
                key=f"reference_map_v3_{mode}",
            )

            st.caption(
                f"Harita sağlayıcısı: {mode} | "
                f"Kenar sayısı: {edge_count}"
            )

        st.caption(
            "Kayıtlı yol ağı verisinin akademik "
            "gösterimi. Gerçek afet yönlendirmesi "
            "sağlamaz."
        )

        st.caption(
            "© OpenStreetMap contributors"
        )

    except Exception as exc:

        # Avoid exposing API credentials in UI errors.
        st.error(
            "Harita yüklenemedi. "
            f"Hata türü: {type(exc).__name__}"
        )
