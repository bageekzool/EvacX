import pandas as pd
import streamlit as st

from src.multi_scenario_loader import load_all_scenarios


SCENARIO_LABELS = {
    "fire_increasing_v1": "Yangın - Artan Risk",
    "fire_recovery_v1": "Yangın - İyileşen Risk",
    "fire_fluctuating_v1": "Yangın - Dalgalanan Risk",
    "flood_increasing_v1": "Sel - Artan Risk",
    "flood_recovery_v1": "Sel - İyileşen Risk",
    "flood_fluctuating_v1": "Sel - Dalgalanan Risk",
}


def render_final_scenarios():

    st.subheader("Afet Senaryoları")

    scenarios = load_all_scenarios()

    selected = st.selectbox(
        "Senaryo",
        list(scenarios),
        format_func=lambda key: SCENARIO_LABELS.get(
            key, key
        ),
        key="final_scenario_selection",
    )

    scenario = scenarios[selected]

    timeline = scenario.create_timeline()

    records = [
        {
            "Zaman Adımı": f"T{frame.step}",
            "Risk Şiddeti": frame.intensity,
        }
        for frame in timeline.frames()
    ]

    st.line_chart(
        pd.DataFrame(records).set_index("Zaman Adımı"),
        color="#2dd4bf",
        height=260,
        y_label="Risk şiddeti",
    )

    st.divider()

    st.markdown("#### Senaryo Tablosu")

    rows = []

    for scenario_id, item in scenarios.items():

        row = {
            "Senaryo": SCENARIO_LABELS.get(
                scenario_id, scenario_id
            ),
        }

        for frame in item.create_timeline().frames():

            row[f"T{frame.step}"] = frame.intensity

        rows.append(row)

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
    )

    st.caption(
        "Risk şiddeti 0 ile 1 arasındadır. "
        "T0-T6 adımları sentetik simülasyon adımlarıdır."
    )
