# -*- coding: utf-8 -*-

from pathlib import Path
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from streamlit_option_menu import option_menu


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from app.components.geographic_view import render_geographic_view
from app.components.spatial_dashboard import render_spatial_dashboard

from app.components.network_analysis import render_network_analysis



# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AfetRoute",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


CSS_PATH = ROOT / "app" / "styles.css"

st.markdown(
    f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)


# =====================================================
# CONSTANTS
# =====================================================

PAGE_SIMULATION = "Sim\u00fclasyon"
PAGE_ANALYSIS = "Analizler"
PAGE_SCENARIOS = "Senaryolar"

POSITIONS = {
    "A": (0, 1),
    "B": (1, 2),
    "C": (2, 1),
    "D": (1, 0),
    "E": (3, 1),
}

COLORS = {
    "background": "#0b1220",
    "surface": "#131e30",
    "primary": "#2dd4bf",
    "muted": "#94a3b8",
    "border": "#263449",
    "danger": "#ef4444",
}


# =====================================================
# NAVIGATION
# =====================================================

def render_navigation():

    brand_col, nav_col = st.columns(
        [1, 2.6],
        vertical_alignment="center",
    )

    with brand_col:
        st.empty()

    with nav_col:

        page = option_menu(
            menu_title=None,
            options=[
                PAGE_SIMULATION,
                PAGE_ANALYSIS,
                PAGE_SCENARIOS,
            ],
            icons=[
                "diagram-3",
                "bar-chart-line",
                "layers",
            ],
            orientation="horizontal",
            default_index=0,
            key="main_navigation",
            styles={
                "container": {
                    "padding": "5px!important",
                    "background-color": "#0b1220",
                    "border-radius": "12px",
                },
                "icon": {
                    "color": "#94a3b8",
                    "font-size": "16px",
                },
                "nav-link": {
                    "color": "#94a3b8",
                    "font-size": "15px",
                    "font-weight": "600",
                    "font-family": "Segoe UI, Arial, sans-serif",
                    "text-align": "center",
                    "margin": "2px",
                    "padding": "12px 15px",
                    "--hover-color": "#162133",
                },
                "nav-link-selected": {
                    "background-color": "#132d33",
                    "color": "#2dd4bf",
                    "border-radius": "8px",
                },
            },
        )

    st.divider()

    return page

# =====================================================
# HELPER FUNCTIONS
# =====================================================



def apply_chart_style(fig, height=350):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=COLORS["surface"],
        plot_bgcolor=COLORS["background"],
        font=dict(
            family="Segoe UI, Arial, sans-serif",
            color="#cbd5e1",
        ),
        height=height,
        margin=dict(
            l=30,
            r=25,
            t=45,
            b=30,
        ),
        legend=dict(
            orientation="h",
            y=1.15,
        ),
    )

    fig.update_xaxes(
        gridcolor="#1e293b",
    )

    fig.update_yaxes(
        gridcolor="#1e293b",
    )

    return fig


# =====================================================
# 2D SYNTHETIC NETWORK
# =====================================================



# =====================================================
# SIMULATION PAGE
# =====================================================

def render_simulation():

    mode = st.radio(
        "Görünüm",
        ["Kırşehir Haritası", "Dinamik Optimizasyon"],
        horizontal=True,
        key="final_simulation_mode",
        label_visibility="collapsed",
    )

    if mode == "Kırşehir Haritası":
        render_geographic_view()
    else:
        render_spatial_dashboard()




# =====================================================
# PERFORMANCE ANALYSIS PAGE
# =====================================================

def render_analysis():
    render_network_analysis()
    st.divider()


    st.subheader(
        "Deneysel Performans Sonuçları"
    )

    archive = (
        ROOT
        / "docs"
        / "m4_1_results"
    )

    report_path = (
        archive
        / "final_simulation_overall.csv"
    )

    summary_path = (
        archive
        / "final_simulation_summary.json"
    )

    if not report_path.is_file():

        st.warning(
            "Arşivlenmiş sonuç dosyası bulunamadı."
        )

        return

    performance = pd.read_csv(report_path)

    if summary_path.is_file():

        import json

        summary = json.loads(
            summary_path.read_text(
                encoding="utf-8-sig"
            )
        )

        a, b, c = st.columns(3)

        a.metric(
            "Arama Değerlendirmesi",
            summary["search_evaluations"],
        )

        b.metric(
            "Politika Kararı",
            summary["policy_decisions"],
        )

        c.metric(
            "Doğrulama Hatası",
            summary["validation_failures"],
        )

    labels = {
        "always_best": "Always Best",
        "threshold_0pct": "Threshold %0",
        "threshold_5pct": "Threshold %5",
    }

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader(
                "Çözüm Değişimleri"
            )

            chart = go.Figure(
                go.Bar(
                    x=performance["policy_id"].map(
                        labels
                    ),
                    y=performance["switches"],
                    marker_color=[
                        "#64748b",
                        "#94a3b8",
                        "#14b8a6",
                    ],
                    text=performance["switches"],
                    textposition="outside",
                )
            )

            apply_chart_style(
                chart,
                height=340,
            )

            chart.update_layout(
                yaxis_title="Değişim Sayısı"
            )

            st.plotly_chart(
                chart,
                use_container_width=True,
            )

    with right:

        with st.container(border=True):

            st.subheader(
                "Amaç Fonksiyonu Farkı"
            )

            chart = go.Figure(
                go.Bar(
                    x=performance["policy_id"].map(
                        labels
                    ),

                    y=performance[
                        "pooled_relative_gap_percent"
                    ],

                    marker_color=[
                        "#64748b",
                        "#94a3b8",
                        "#14b8a6",
                    ],

                    text=performance[
                        "pooled_relative_gap_percent"
                    ].round(4),

                    textposition="outside",
                )
            )

            apply_chart_style(
                chart,
                height=340,
            )

            chart.update_layout(
                yaxis_title="Göreli Amaç Farkı (%)"
            )

            st.plotly_chart(
                chart,
                use_container_width=True,
            )

    st.dataframe(
        performance,
        hide_index=True,
        use_container_width=True,
    )

    st.caption(
        "M4.1.4 kontrollü sentetik ağ deneyleri."
    )


# =====================================================
# SCENARIO LIBRARY PAGE
# =====================================================

def render_scenarios():

    from src.multi_scenario_loader import (
        load_all_scenarios,
    )

    st.subheader(
        "Senaryo Kütüphanesi"
    )

    scenarios = load_all_scenarios()

    hazard_labels = {
        "synthetic_fire": "Yangın",
        "synthetic_flood": "Sel",
    }

    hazard_colors = {
        "synthetic_fire": "#f97316",
        "synthetic_flood": "#38bdf8",
    }

    scenario_labels = {
        "increasing": "Artan Risk",
        "recovery": "İyileşen Risk",
        "fluctuating": "Dalgalanan Risk",
    }

    for hazard_type in (
        "synthetic_fire",
        "synthetic_flood",
    ):

        st.markdown(
            f"### {hazard_labels[hazard_type]}"
        )

        columns = st.columns(3)

        matching = [
            scenario
            for scenario in scenarios.values()
            if scenario.hazard_type == hazard_type
        ]

        for column, scenario in zip(
            columns,
            matching,
        ):

            with column:

                with st.container(border=True):

                    profile = (
                        scenario.scenario_id
                        .split("_")[1]
                    )

                    title = scenario_labels.get(
                        profile,
                        scenario.scenario_id,
                    )

                    st.markdown(
                        f"#### {title}"
                    )

                    timeline = (
                        scenario.create_timeline()
                    )

                    frames = timeline.frames()

                    chart = go.Figure(
                        go.Scatter(
                            x=[
                                frame.step
                                for frame in frames
                            ],

                            y=[
                                frame.intensity
                                for frame in frames
                            ],

                            mode="lines+markers",
                            fill="tozeroy",

                            line=dict(
                                color=hazard_colors[
                                    hazard_type
                                ],
                                width=3,
                            ),
                        )
                    )

                    apply_chart_style(
                        chart,
                        height=220,
                    )

                    chart.update_layout(
                        yaxis_range=[0, 1.05],
                        xaxis_title="Zaman Adımı",
                        yaxis_title="Risk",
                    )

                    st.plotly_chart(
                        chart,
                        use_container_width=True,
                    )

                    st.caption(
                        scenario.scenario_id
                    )


# =====================================================
# APPLICATION FOOTER
# =====================================================

def render_footer():

    st.divider()

    st.markdown(
        """
        <div class="app-footer">
            AfetRoute &copy; 2026
            &middot; Akademik Optimizasyon Projesi
            <br>
            Sentetik e&#287;itim sim&uuml;lasyonu;
            ger&ccedil;ek afet y&ouml;nlendirmesi
            i&ccedil;in kullan&#305;lmaz.
        </div>
        """,
        unsafe_allow_html=True,
    )


# =====================================================
# MAIN
# =====================================================

def main():

    page = render_navigation()

    if page == PAGE_SIMULATION:

        render_simulation()

    elif page == PAGE_ANALYSIS:

        render_analysis()

    elif page == PAGE_SCENARIOS:

        render_scenarios()

    render_footer()


if __name__ == "__main__":
    main()
