# -*- coding: utf-8 -*-

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.components.map_view import load_reference_graph

from app.services.network_simulation import (
    run_network_simulation,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)


SCENARIO_LABELS = {
    "fire_increasing_v1": "Yangın - Artan Risk",
    "fire_recovery_v1": "Yangın - İyileşen Risk",
    "fire_fluctuating_v1": "Yangın - Dalgalanan Risk",
    "flood_increasing_v1": "Sel - Artan Risk",
    "flood_recovery_v1": "Sel - İyileşen Risk",
    "flood_fluctuating_v1": "Sel - Dalgalanan Risk",
}


def summarize_live_result(result):

    data = pd.DataFrame(result["records"])

    available = data[data["available"]]

    switches = int(data["switch"].sum())

    forced = int(data["forced_switch"].sum())

    objective = (
        float(available["selected_objective"].sum())
        if not available.empty
        else None
    )

    optimum = (
        float(available["optimal_objective"].sum())
        if not available.empty
        else None
    )

    relative_gap = None

    if objective is not None and optimum is not None:

        if optimum > 0:

            relative_gap = (
                100 * max(0.0, objective - optimum)
                / optimum
            )

        elif math.isclose(
            objective,
            optimum,
            abs_tol=1e-8,
        ):

            relative_gap = 0.0

    return {
        "frames": len(data),
        "available_frames": len(available),
        "availability_percent": (
            100 * len(available) / len(data)
            if len(data) else 0.0
        ),
        "switches": switches,
        "forced_switches": forced,
        "voluntary_switches": switches - forced,
        "total_objective": objective,
        "total_optimum": optimum,
        "relative_gap_percent": relative_gap,
    }


def create_objective_chart(data):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["step"],
            y=data["optimal_objective"],
            mode="lines+markers",
            name="Optimal Çözüm",
            line=dict(
                color="#94a3b8",
                width=2,
                dash="dash",
            ),
        )
    )

    fig.add_trace(
        go.Scatter(
            x=data["step"],
            y=data["selected_objective"],
            mode="lines+markers",
            name="Seçilen Çözüm",
            line=dict(
                color="#2dd4bf",
                width=3,
            ),
        )
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#131e30",
        plot_bgcolor="#0b1220",
        height=350,
        xaxis_title="Zaman Adımı",
        yaxis_title="Amaç Değeri",
        margin=dict(
            l=30, r=20, t=30, b=30
        ),
        legend=dict(
            orientation="h",
            y=1.12,
        ),
    )

    fig.update_xaxes(
        dtick=1,
        gridcolor="#1e293b",
    )

    fig.update_yaxes(
        gridcolor="#1e293b",
    )

    return fig


def create_feasibility_chart(data):

    fig = go.Figure()

    fig.add_bar(
        x=data["step"],
        y=data["feasible_edges"],
        name="Uygun Kenarlar",
        marker_color="#2dd4bf",
    )

    fig.add_bar(
        x=data["step"],
        y=data["infeasible_edges"],
        name="Uygun Olmayan Kenarlar",
        marker_color="#f87171",
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#131e30",
        plot_bgcolor="#0b1220",
        barmode="stack",
        height=320,
        xaxis_title="Zaman Adımı",
        yaxis_title="Kenar Sayısı",
        margin=dict(
            l=30, r=20, t=30, b=30
        ),
        legend=dict(
            orientation="h",
            y=1.12,
        ),
    )

    fig.update_xaxes(dtick=1)

    return fig


def format_number(value, digits=3):

    if value is None or pd.isna(value):
        return "—"

    return f"{value:.{digits}f}"


def render_large_network_simulation():

    st.subheader(
        "Geniş Ölçekli Dinamik Simülasyon"
    )

    st.caption(
        "Kırşehir V2 ağ topolojisi temel alınarak "
        "oluşturulan sentetik ağ üzerinde akademik "
        "optimizasyon deneyidir. Gerçek coğrafi "
        "tahliye yönlendirmesi sağlamaz."
    )

    scenarios = load_all_scenarios()

    with st.form("large_network_form"):

        a, b, c = st.columns(3)

        scenario = a.selectbox(
            "Afet Senaryosu",
            list(scenarios),
            format_func=lambda item:
                SCENARIO_LABELS.get(item, item),
        )

        risk_weight = b.slider(
            "Risk Ağırlığı (%)",
            min_value=0,
            max_value=100,
            value=60,
            step=5,
        )

        threshold = c.slider(
            "İyileşme Eşiği (%)",
            min_value=0,
            max_value=20,
            value=5,
            step=1,
        )

        st.caption(
            f"Mesafe ağırlığı: %{100 - risk_weight} | "
            "Dijkstra ve A* karşılaştırmalı değerlendirme"
        )

        submitted = st.form_submit_button(
            "Geniş Ağ Simülasyonunu Başlat",
            use_container_width=True,
        )

    if submitted:

        st.session_state.pop(
            "large_network_result",
            None,
        )

        try:

            with st.spinner(
                "Simülasyon hesaplanıyor..."
            ):

                graph = load_reference_graph()

                result = run_network_simulation(
                    reference_graph=graph,
                    scenario_id=scenario,
                    risk_weight=risk_weight / 100,
                    threshold=threshold / 100,
                    seed=42,
                )

            st.session_state[
                "large_network_result"
            ] = result

            st.session_state[
                "large_network_step"
            ] = 0

        except Exception as exc:

            st.error(
                "Simülasyon tamamlanamadı. "
                f"Hata türü: {type(exc).__name__}"
            )

            return

    result = st.session_state.get(
        "large_network_result"
    )

    if result is None:
        return

    data = pd.DataFrame(result["records"])

    summary = summarize_live_result(result)

    st.caption(
        "Aktif deney: "
        + SCENARIO_LABELS.get(
            result["scenario_id"],
            result["scenario_id"],
        )
        + f" | Risk: %{result['risk_weight'] * 100:.0f}"
        + f" | Eşik: %{result['threshold'] * 100:.0f}"
    )

    a, b, c, d = st.columns(4)

    a.metric("Düğüm", result["nodes"])
    b.metric("Yönlü Kenar", result["edges"])

    c.metric(
        "Çözüm Değişimi",
        summary["switches"],
    )

    d.metric(
        "Bulunabilirlik",
        f"%{summary['availability_percent']:.2f}",
    )

    step = st.slider(
        "Zaman Adımı",
        min_value=0,
        max_value=len(data) - 1,
        key="large_network_step",
    )

    row = data.iloc[step]

    a, b, c, d = st.columns(4)

    a.metric(
        "Risk Şiddeti",
        format_number(row["intensity"], 2),
    )

    b.metric(
        "Seçilen Amaç Değeri",
        format_number(
            row["selected_objective"]
        ),
    )

    c.metric(
        "Optimal Amaç Değeri",
        format_number(
            row["optimal_objective"]
        ),
    )

    d.metric(
        "Uygun Olmayan Kenar",
        int(row["infeasible_edges"]),
    )

    a, b, c = st.columns(3)

    a.metric(
        "Dijkstra",
        format_number(
            row["dijkstra_runtime_ms"]
        ) + " ms",
    )

    b.metric(
        "A*",
        format_number(
            row["astar_runtime_ms"]
        ) + " ms",
    )

    c.metric(
        "Amaç Farkı",
        format_number(
            row["objective_gap"]
        ),
    )

    if not bool(row["available"]):

        st.warning(
            "Bu deney adımında uygun çözüm yok."
        )

    elif bool(row["forced_switch"]):

        st.warning(
            "Zorunlu çözüm değişimi."
        )

    elif bool(row["switch"]):

        st.info(
            "İsteğe bağlı çözüm değişimi."
        )

    else:

        st.info(
            "Bu adımda çözüm değişimi yok."
        )

    st.plotly_chart(
        create_objective_chart(data),
        use_container_width=True,
        key="large_live_objective",
    )

    st.plotly_chart(
        create_feasibility_chart(data),
        use_container_width=True,
        key="large_live_feasibility",
    )

    st.caption(
        "A* bu soyut ağ deneyinde sıfır sezgisel "
        "fonksiyon kullanır. Ölçülen süreler "
        "tek çalıştırmaya aittir."
    )

    with st.expander(
        "Simülasyon Sonuçları"
    ):

        st.dataframe(
            data,
            hide_index=True,
            use_container_width=True,
        )

        export_data = data.assign(
            scenario_id=result["scenario_id"],
            risk_weight=result["risk_weight"],
            threshold=result["threshold"],
            simulation_only=True,
            geographic_routing=False,
        )

        st.download_button(
            "Sonuçları İndir (CSV)",
            data=export_data.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="large_network_simulation.csv",
            mime="text/csv",
            key="large_live_download",
        )
