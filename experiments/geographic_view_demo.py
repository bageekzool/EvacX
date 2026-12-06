# -*- coding: utf-8 -*-

import sys
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from app.components.geographic_view import (
    render_geographic_view,
)


st.set_page_config(
    page_title="Kırşehir Geographic Visualization",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.subheader("Kırşehir — Coğrafi Görselleştirme")

render_geographic_view()