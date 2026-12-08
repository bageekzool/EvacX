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

    brand, navigation = st.columns(
        [1, 3],
        vertical_alignment="center",
        gap="medium",
    )

    with brand:

        st.markdown(
            """
            <div style="
                font-size: 32px;
                font-weight: 800;
                letter-spacing: -1.5px;
                line-height: 1.2;
                padding: 4px 0;
                font-family: Inter, sans-serif;
            ">
                <span style="color:#f1f5f9;">Evac</span><span style="color:#2dd4bf;">X</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with navigation:

        page = option_menu(
            menu_title=None,
            options=[
                "Sim\u00fclasyon",
                "Analizler",
                "Senaryolar",
            ],
            icons=[
                "diagram-3",
                "bar-chart-line",
                "layers",
            ],
            orientation="horizontal",
            default_index=0,
            key="evacx_navigation",
            styles={
                "container": {
                    "padding": "0!important",
                    "background-color": "transparent",
                },
                "icon": {
                    "font-size": "16px",
                },
                "nav-link": {
                    "font-size": "15px",
                    "font-weight": "600",
                    "text-align": "center",
                    "color": "#94a3b8",
                    "margin": "0px",
                    "padding": "12px 16px",
                    "border-radius": "8px",
                    "--hover-color": "#172334",
                },
                "nav-link-selected": {
                    "background-color": "#133136",
                    "color": "#2dd4bf",
                    "font-weight": "600",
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
    from app.components.final_analysis import render_final_analysis
    render_final_analysis()


# =====================================================
# SCENARIO LIBRARY PAGE
# =====================================================

def render_scenarios():
    from app.components.final_scenarios import render_final_scenarios
    render_final_scenarios()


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
