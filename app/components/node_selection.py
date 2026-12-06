# -*- coding: utf-8 -*-

import math

import plotly.graph_objects as go
import streamlit as st


RISK_COLORS = {
    "normal": "#475569",
    "low": "#eab308",
    "medium": "#f97316",
    "high": "#ef4444",
    "critical": "#991b1b",
}

RISK_LABELS = {
    "normal": "Normal",
    "low": "Düşük Risk",
    "medium": "Orta Risk",
    "high": "Yüksek Risk",
    "critical": "Çok Yüksek Risk",
}


def classify_risk(risk):

    if not math.isfinite(risk) or not 0 <= risk <= 1:
        raise ValueError("Invalid risk value.")

    if risk == 0:
        return "normal"

    if risk <= 0.3:
        return "low"

    if risk <= 0.6:
        return "medium"

    if risk <= 0.8:
        return "high"

    return "critical"


def create_selection_figure(
    graph,
    source=None,
    target=None,
    risks=None,
    hazard_center=None,
    hazard_radius=None,
    hazard_type="synthetic_fire",
    intensity=0.0,
    selected_path=None,
):

    if (
        graph.graph.get("coordinate_system")
        != "synthetic_cartesian"
    ):
        raise ValueError("Expected synthetic network.")

    risks = {} if risks is None else risks

    fig = go.Figure()

    groups = {
        name: {"x": [], "y": []}
        for name in RISK_COLORS
    }

    for u, v, key in graph.edges(keys=True):

        a = graph.nodes[u]
        b = graph.nodes[v]

        risk = float(
            risks.get((u, v, key), 0.0)
        )

        category = classify_risk(risk)

        groups[category]["x"].extend([
            a["x"], b["x"], None
        ])

        groups[category]["y"].extend([
            a["y"], b["y"], None
        ])

    if (
        hazard_center is not None
        and hazard_radius is not None
        and intensity > 0
    ):

        cx, cy = hazard_center

        color = (
            "#ef4444"
            if hazard_type == "synthetic_fire"
            else "#3b82f6"
        )

        fig.add_shape(
            type="circle",
            x0=cx - hazard_radius,
            y0=cy - hazard_radius,
            x1=cx + hazard_radius,
            y1=cy + hazard_radius,
            fillcolor=color,
            opacity=0.12 * intensity,
            line=dict(
                color=color,
                width=2,
                dash="dash",
            ),
            layer="below",
        )

    for category, coordinates in groups.items():

        if not coordinates["x"]:
            continue

        fig.add_trace(
            go.Scatter(
                x=coordinates["x"],
                y=coordinates["y"],
                mode="lines",
                line=dict(
                    color=RISK_COLORS[category],
                    width=(
                        1.5
                        if category == "normal"
                        else 2.8
                    ),
                ),
                name=RISK_LABELS[category],
                hoverinfo="skip",
            )
        )

    if selected_path is not None:

        path_x = []
        path_y = []

        for u, v, key in selected_path:

            if not graph.has_edge(u, v, key):
                raise ValueError("Invalid selected edge.")

            a = graph.nodes[u]
            b = graph.nodes[v]

            path_x.extend([a["x"], b["x"], None])
            path_y.extend([a["y"], b["y"], None])

        if path_x:

            fig.add_trace(
                go.Scatter(
                    x=path_x,
                    y=path_y,
                    mode="lines",
                    name="Seçilen Çözüm",
                    line=dict(
                        color="#2dd4bf",
                        width=5,
                    ),
                    hoverinfo="skip",
                )
            )

    nodes = list(graph.nodes)

    colors = []
    sizes = []

    for node in nodes:

        if node == source:
            colors.append("#22c55e")
            sizes.append(15)

        elif node == target:
            colors.append("#3b82f6")
            sizes.append(15)

        else:
            colors.append("#94a3b8")
            sizes.append(6)

    fig.add_trace(
        go.Scatter(
            x=[graph.nodes[n]["x"] for n in nodes],
            y=[graph.nodes[n]["y"] for n in nodes],
            mode="markers",
            name="Düğümler",
            customdata=nodes,
            marker=dict(
                color=colors,
                size=sizes,
            ),
            hovertemplate=(
                "Düğüm: %{customdata}"
                "<extra></extra>"
            ),
            showlegend=False,
        )
    )

    xs = [graph.nodes[n]["x"] for n in graph.nodes]
    ys = [graph.nodes[n]["y"] for n in graph.nodes]

    padding = 60.0

    x_range = [
        min(xs) - padding,
        max(xs) + padding,
    ]

    y_range = [
        min(ys) - padding,
        max(ys) + padding,
    ]

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        height=650,

        clickmode="event+select",
        dragmode="pan",

        margin=dict(
            l=10, r=10, t=45, b=10
        ),

        legend=dict(
            orientation="h",
            x=0.5,
            xanchor="center",
            y=1.02,
        ),

        xaxis=dict(
            visible=False,
            range=x_range,
            autorange=False,
            constrain="domain",
        ),

        yaxis=dict(
            visible=False,
            range=y_range,
            autorange=False,
            scaleanchor="x",
            scaleratio=1,
            constrain="domain",
        ),

        uirevision="spatial_network_v2",
    )

    return fig


def render_node_selection(
    graph,
    risks=None,
    hazard_center=None,
    hazard_radius=None,
    hazard_type="synthetic_fire",
    intensity=0.0,
    selected_path=None,
):

    defaults = {
        "selected_source": None,
        "selected_target": None,
        "selection_revision": 0,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value

    if st.button(
        "Seçimi Temizle",
        key="reset_nodes",
    ):

        st.session_state.selected_source = None
        st.session_state.selected_target = None
        st.session_state.selection_revision += 1

    source = st.session_state.selected_source
    target = st.session_state.selected_target

    if source is None:
        st.info("Başlangıç düğümünü seçiniz.")

    elif target is None:
        st.info("Hedef düğümünü seçiniz.")

    else:
        st.success("Başlangıç ve hedef seçildi.")

    figure = create_selection_figure(
        graph=graph,
        source=source,
        target=target,
        risks=risks,
        hazard_center=hazard_center,
        hazard_radius=hazard_radius,
        hazard_type=hazard_type,
        intensity=intensity,
        selected_path=selected_path,
    )

    node_trace_index = len(figure.data) - 1

    event = st.plotly_chart(
        figure,
        use_container_width=True,
        on_select="rerun",
        selection_mode="points",
        key=(
            "interactive_network_"
            + str(st.session_state.selection_revision)
            + "_"
            + hazard_type
            + "_"
            + str(intensity)
        ),
        config={
            "displaylogo": False,
            "scrollZoom": True,
        },
    )

    points = event.selection.points

    if points and target is None:

        point = points[-1]

        if (
            point.get("curve_number") == node_trace_index
            and point.get("customdata") is not None
        ):

            node = int(point["customdata"])

            if node in graph:

                changed = False

                if source is None:

                    st.session_state.selected_source = node
                    changed = True

                elif node != source:

                    st.session_state.selected_target = node
                    changed = True

                if changed:

                    st.session_state.selection_revision += 1
                    st.rerun()

    a, b = st.columns(2)

    a.metric(
        "Başlangıç",
        source if source is not None else "—",
    )

    b.metric(
        "Hedef",
        target if target is not None else "—",
    )

    return source, target
