import streamlit as st

from streamlit_folium import st_folium


def render_stable_map(fig, **kwargs):

    mode = st.session_state.get(
        "geographic_map_mode",
        "default",
    )

    revision = st.session_state.get(
        "geo_revision",
        0,
    )

    for argument in (
        "on_change",
        "center",
        "zoom",
        "feature_group_to_add",
        "layer_control",
    ):
        kwargs.pop(argument, None)

    kwargs["key"] = (
        f"evacx_map_{mode}_{revision}"
    )

    kwargs["returned_objects"] = [
        "last_clicked",
    ]

    kwargs["return_on_hover"] = False

    return dict(
        st_folium(fig, **kwargs) or {}
    )
