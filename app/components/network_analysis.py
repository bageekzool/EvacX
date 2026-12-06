# -*- coding: utf-8 -*-

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[2]

RESULT_PATH = (
    ROOT
    / "reports"
    / "tables"
    / "network_simulation_results.csv"
)

SCENARIO_LABELS = {
    "fire_increasing_v1": "Yangın - Artan",
    "fire_recovery_v1": "Yangın - İyileşen",
    "fire_fluctuating_v1": "Yangın - Dalgalanan",
    "flood_increasing_v1": "Sel - Artan",
    "flood_recovery_v1": "Sel - İyileşen",
    "flood_fluctuating_v1": "Sel - Dalgalanan",
}


def load_network_results():

    if not RESULT_PATH.is_file():
        raise FileNotFoundError(RESULT_PATH)

    data = pd.read_csv(RESULT_PATH)

    required = {
        "scenario_id",
        "threshold",
        "step",
        "available",
        "switch",
        "forced_switch",
        "selected_objective",
        "optimal_objective",
        "objective_gap",
        "dijkstra_runtime_ms",
        "astar_runtime_ms",
    }

    missing = required - set(data.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if len(data) != 84:
        raise ValueError("Unexpected record count.")

    return data


def summarize_network_results(data):

    grouped = data.groupby("threshold").agg(
        frames=("step", "count"),
        available=("available", "sum"),
        switches=("switch", "sum"),
        forced_switches=("forced_switch", "sum"),
        total_objective=("selected_objective", "sum"),
        optimal_objective=("optimal_objective", "sum"),
        mean_gap=("objective_gap", "mean"),
        max_gap=("objective_gap", "max"),
        dijkstra_ms=("dijkstra_runtime_ms", "mean"),
        astar_ms=("astar_runtime_ms", "mean"),
    )

    baseline = grouped.loc[0.0]
    candidate = grouped.loc[0.05]

    saved = (
        baseline["switches"]
        - candidate["switches"]
    )

    reduction = (
        100 * saved / baseline["switches"]
        if baseline["switches"] > 0
        else None
    )

    gap = (
        candidate["total_objective"]
        - baseline["total_objective"]
    )

    relative_gap = (
        100 * gap / baseline["total_objective"]
        if baseline["total_objective"] > 0
        else None
    )

    return {
        "grouped": grouped,
        "switches_saved": int(saved),
        "switch_reduction_percent": reduction,
        "relative_gap_percent": relative_gap,
        "available_percent": (
            100 * candidate["available"]
            / candidate["frames"]
        ),
    }


def style_figure(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#131e30",
        plot_bgcolor="#0b1220",
        height=380,
        margin=dict(
            l=30,
            r=20,
            t=50,
            b=40,
        ),
        legend=dict(
            orientation="h",
            y=1.15,
        ),
        font=dict(color="#e2e8f0"),
        barmode="group",
    )

    fig.update_yaxes(
        gridcolor="#1e293b"
    )

    return fig


def create_switch_figure(data):

    grouped = (
        data.groupby(
            ["scenario_id", "threshold"]
        )["switch"]
        .sum()
        .unstack()
    )

    labels = [
        SCENARIO_LABELS.get(index, index)
        for index in grouped.index
    ]

    fig = go.Figure()

    fig.add_bar(
        x=labels,
        y=grouped[0.0],
        name="%0 Eşik",
        marker_color="#94a3b8",
    )

    fig.add_bar(
        x=labels,
        y=grouped[0.05],
        name="%5 Eşik",
        marker_color="#2dd4bf",
    )

    fig.update_yaxes(
        title="Çözüm Değişimi",
        rangemode="tozero",
        dtick=1,
    )

    return style_figure(fig)


def create_objective_figure(data, scenario_id):

    selected = data[
        data["scenario_id"] == scenario_id
    ]

    fig = go.Figure()

    for threshold, color in (
        (0.0, "#94a3b8"),
        (0.05, "#2dd4bf"),
    ):

        rows = selected[
            selected["threshold"] == threshold
        ].sort_values("step")

        fig.add_trace(
            go.Scatter(
                x=rows["step"],
                y=rows["selected_objective"],
                mode="lines+markers",
                name=f"%{threshold * 100:.0f} Eşik",
                line=dict(
                    color=color,
                    width=3,
                ),
            )
        )

    fig.update_xaxes(
        title="Zaman Adımı",
        dtick=1,
    )

    fig.update_yaxes(
        title="Amaç Değeri"
    )

    return style_figure(fig)


def render_network_analysis():

    st.subheader(
        "Geniş Ölçekli Ağ Analizi"
    )

    st.caption(
        "Kırşehir V2 ağ topolojisinden türetilmiş "
        "anonim ve sentetik optimizasyon deneyleri. "
        "Gerçek coğrafi rota yönlendirmesi değildir."
    )

    try:

        data = load_network_results()
        summary = summarize_network_results(data)

    except (
        FileNotFoundError,
        ValueError,
        KeyError,
    ) as exc:

        st.warning(
            f"Analiz verisi yüklenemedi: {exc}"
        )

        return

    a, b, c = st.columns(3)

    a.metric("Düğüm", "3.960")
    b.metric("Yönlü Kenar", "11.271")
    c.metric("Deney Adımı", len(data))

    a, b, c, d = st.columns(4)

    reduction = summary["switch_reduction_percent"]
    gap = summary["relative_gap_percent"]

    a.metric(
        "Değişim Azalması",
        f"%{reduction:.2f}"
        if reduction is not None else "—",
    )

    b.metric(
        "Göreli Amaç Farkı",
        f"%{gap:.4f}"
        if gap is not None else "—",
    )

    c.metric(
        "Bulunabilirlik",
        f"%{summary['available_percent']:.2f}",
    )

    d.metric(
        "Önlenen Değişim",
        summary["switches_saved"],
    )

    st.markdown("#### Senaryo Karşılaştırması")

    st.plotly_chart(
        create_switch_figure(data),
        use_container_width=True,
        key="expanded_network_switches",
    )

    scenario = st.selectbox(
        "Senaryo Seçiniz",
        sorted(data["scenario_id"].unique()),
        format_func=lambda value:
            SCENARIO_LABELS.get(value, value),
        key="expanded_network_scenario",
    )

    st.plotly_chart(
        create_objective_figure(
            data,
            scenario,
        ),
        use_container_width=True,
        key="expanded_network_objective",
    )

    with st.expander("Deney Sonuçları"):

        st.dataframe(
            summary["grouped"],
            use_container_width=True,
        )

        st.dataframe(
            data,
            hide_index=True,
            use_container_width=True,
        )

        st.download_button(
            "Deney Sonuçlarını İndir (CSV)",
            data=data.to_csv(
                index=False
            ).encode("utf-8-sig"),
            file_name="network_simulation_results.csv",
            mime="text/csv",
            key="expanded_network_csv",
        )
