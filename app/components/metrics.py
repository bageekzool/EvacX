# -*- coding: utf-8 -*-

import math
import pandas as pd
import streamlit as st


EVENT_LABELS = {
    "solution_available": "Çözüm mevcut",
    "retained": "Önceki çözüm korundu",
    "voluntary_switch": "İsteğe bağlı çözüm değişimi",
    "forced_switch": "Zorunlu çözüm değişimi",
    "solution_loss": "Çözüm kaybı",
    "unavailable": "Çözüm mevcut değil",
}


def calculate_snapshot_metrics(snapshot, record):

    graph = snapshot["graph"]

    selected = snapshot["selected_path"]

    feasible_edges = sum(
        data["feasible"] is True
        for _, _, _, data in graph.edges(
            keys=True,
            data=True,
        )
    )

    total_edges = graph.number_of_edges()

    metrics = {
        "nodes": graph.number_of_nodes(),
        "edges": total_edges,

        "feasible_edges": feasible_edges,

        "infeasible_edges":
            total_edges - feasible_edges,

        "distance_cost": None,
        "risk_cost": None,
        "maximum_risk": None,
        "relative_gap_percent": None,
        "possible_improvement_percent": None,
        "selected_edges": [],
    }

    if selected is None:
        return metrics

    selected_edges = []

    for u, v, key in selected:

        data = graph[u][v][key]

        selected_edges.append({
            "Başlangıç": u,
            "Bitiş": v,
            "Kenar Anahtarı": key,
            "Mesafe (m)": float(data["length"]),
            "Sentetik Risk": float(data["risk"]),
            "Mesafe Maliyeti": float(data["distance_cost"]),
            "Risk Maliyeti": float(data["risk_cost"]),
            "Birleşik Maliyet": float(data["combined_cost"]),
        })

    metrics["selected_edges"] = selected_edges

    metrics["distance_cost"] = math.fsum(
        edge["Mesafe Maliyeti"]
        for edge in selected_edges
    )

    metrics["risk_cost"] = math.fsum(
        edge["Risk Maliyeti"]
        for edge in selected_edges
    )

    metrics["maximum_risk"] = max(
        (
            edge["Sentetik Risk"]
            for edge in selected_edges
        ),
        default=0.0,
    )

    objective = record["objective"]
    optimum = record["optimal_objective"]

    if objective is not None and optimum is not None:

        gap = max(0.0, objective - optimum)

        if optimum > 0:

            metrics["relative_gap_percent"] = (
                100.0 * gap / optimum
            )

        elif gap == 0:

            metrics["relative_gap_percent"] = 0.0

        if objective > 0:

            metrics["possible_improvement_percent"] = (
                100.0 * gap / objective
            )

        elif gap == 0:

            metrics["possible_improvement_percent"] = 0.0

    return metrics


def format_metric(value, digits=3, suffix=""):

    if value is None:
        return "—"

    return f"{value:.{digits}f}{suffix}"


def render_snapshot_metrics(snapshot, record):

    metrics = calculate_snapshot_metrics(
        snapshot,
        record,
    )

    with st.container(border=True):

        st.subheader("Maliyet ve Karar Analizi")

        st.caption(
            "Kontrollü sentetik ağ değerlendirmesi."
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Mesafe Bileşeni",
            format_metric(metrics["distance_cost"]),
        )

        c2.metric(
            "Risk Bileşeni",
            format_metric(metrics["risk_cost"]),
        )

        c3.metric(
            "Maksimum Sentetik Risk",
            format_metric(metrics["maximum_risk"]),
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Optimal Değerden Fark",
            format_metric(
                metrics["relative_gap_percent"],
                3,
                "%",
            ),
        )

        c5.metric(
            "Olası Ek İyileşme",
            format_metric(
                metrics["possible_improvement_percent"],
                3,
                "%",
            ),
        )

        c6.metric(
            "Kullanılabilir Kenar",
            (
                f"{metrics['feasible_edges']}"
                f"/{metrics['edges']}"
            ),
        )

        event = record["event"]

        label = EVENT_LABELS.get(
            event,
            event,
        )

        st.markdown("#### Karar Durumu")

        if not record["available"]:

            st.warning(label)

        elif event == "retained":

            st.info(label)

        else:

            st.success(label)

        st.caption(
            "Mesafe ve risk bileşenleri, "
            "ağırlıklandırma öncesindeki "
            "normalize edilmiş maliyetlerdir."
        )

        if metrics["selected_edges"]:

            with st.expander("Sentetik Kenar Ayrıntıları"):

                st.dataframe(
                    pd.DataFrame(
                        metrics["selected_edges"]
                    ),
                    hide_index=True,
                    use_container_width=True,
                )
