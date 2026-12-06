# -*- coding: utf-8 -*-

import sys
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from src.simulation_network import (
    create_simulation_network,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from app.components.node_selection import (
    render_node_selection,
)

from app.services.temporal_spatial_simulation import (
    run_temporal_spatial_simulation,
)




SCENARIO_LABELS = {
    "fire_increasing_v1": "Yangın - Artan Risk",
    "fire_recovery_v1": "Yangın - İyileşen Risk",
    "fire_fluctuating_v1": "Yangın - Dalgalanan Risk",
    "flood_increasing_v1": "Sel - Artan Risk",
    "flood_recovery_v1": "Sel - İyileşen Risk",
    "flood_fluctuating_v1": "Sel - Dalgalanan Risk",
}


EVENT_LABELS = {
    "solution_available": "Çözüm bulundu",
    "retained": "Önceki çözüm korundu",
    "forced_switch": "Zorunlu çözüm değişimi",
    "voluntary_switch": "İsteğe bağlı çözüm değişimi",
    "solution_loss": "Çözüm kaybedildi",
    "unavailable": "Uygun çözüm bulunamadı",
}


@st.cache_resource
def load_network():

    return create_simulation_network(
        rows=20,
        columns=20,
        spacing=100.0,
        seed=42,
    )


def format_value(value, digits=3, suffix=""):

    if value is None:
        return "—"

    return f"{value:.{digits}f}{suffix}"


def render_spatial_dashboard():
    graph = load_network()
    scenarios = load_all_scenarios()

    st.subheader("Dinamik Afet Simülasyonu")

    st.caption(
        "Sentetik akademik deney ağı. "
        "Gerçek coğrafi tahliye yönlendirmesi değildir."
    )

    a, b, c = st.columns(3)

    scenario_id = a.selectbox(
        "Afet Senaryosu",
        list(scenarios),
        format_func=lambda item:
            SCENARIO_LABELS.get(item, item),
    )

    algorithm = b.selectbox(
        "Algoritma",
        ["Dijkstra", "A*"],
    )

    policy = c.selectbox(
        "Karar Politikası",
        ["Always Best", "Threshold Based"],
        index=1,
    )

    a, b, c = st.columns(3)

    risk_weight = a.slider(
        "Risk Ağırlığı (%)",
        min_value=0,
        max_value=100,
        value=60,
        step=5,
    )

    radius = b.slider(
        "Sentetik Etki Alanı",
        min_value=100,
        max_value=900,
        value=600,
        step=50,
    )

    threshold = c.slider(
        "İyileşme Eşiği (%)",
        min_value=0,
        max_value=20,
        value=5,
        disabled=(policy == "Always Best"),
    )

    center = (950.0, 950.0)

    source = st.session_state.get("selected_source")
    target = st.session_state.get("selected_target")

    signature = (
        source,
        target,
        scenario_id,
        algorithm,
        policy,
        risk_weight,
        radius,
        threshold,
    )

    saved = st.session_state.get(
        "temporal_spatial_result"
    )

    if saved is not None:

        if saved["signature"] != signature:

            st.session_state.pop(
                "temporal_spatial_result",
                None,
            )

            saved = None


    if st.button(
        "Simülasyonu Başlat",
        type="primary",
        disabled=(
            source is None
            or target is None
            or source == target
        ),
    ):

        with st.spinner("Simülasyon hesaplanıyor..."):

            result = run_temporal_spatial_simulation(
                graph=graph,
                source=source,
                target=target,
                scenario_id=scenario_id,
                center_x=center[0],
                center_y=center[1],
                radius=float(radius),
                risk_weight=risk_weight / 100,
                algorithm=algorithm,
                policy_name=policy,
                threshold=threshold / 100,
            )

        saved = {
            "signature": signature,
            "result": result,
        }

        st.session_state[
            "temporal_spatial_result"
        ] = saved

        st.session_state["temporal_step"] = 0


    risks = None
    selected_path = None
    intensity = 0.0
    record = None

    hazard_type = scenarios[scenario_id].hazard_type

    if saved is not None:

        result = saved["result"]

        step = st.slider(
            "Zaman Adımı",
            min_value=0,
            max_value=len(result["records"]) - 1,
            key="temporal_step",
        )

        snapshot = result["snapshots"][step]
        record = result["records"][step]

        risks = snapshot["risks"]
        selected_path = snapshot["selected_path"]
        intensity = snapshot["intensity"]


    source, target = render_node_selection(
        graph=graph,
        risks=risks,
        hazard_center=center,
        hazard_radius=radius,
        hazard_type=hazard_type,
        intensity=intensity,
        selected_path=selected_path,
    )


    if saved is not None:

        if (source, target) != signature[:2]:

            st.session_state.pop(
                "temporal_spatial_result",
                None,
            )

            st.rerun()


    if record is not None:

        a, b, c, d = st.columns(4)

        a.metric(
            "Risk Şiddeti",
            format_value(record["intensity"], 2),
        )

        b.metric(
            "Mesafe",
            format_value(
                record["distance_m"],
                2,
                " m",
            ),
        )

        c.metric(
            "Amaç Değeri",
            format_value(record["objective"], 4),
        )

        d.metric(
            "Arama Süresi",
            format_value(
                record["runtime_ms"],
                3,
                " ms",
            ),
        )

        message = EVENT_LABELS.get(
            record["event"],
            record["event"],
        )

        if not record["available"]:
            st.warning(message)

        elif record["event"] == "forced_switch":
            st.warning(message)

        else:
            st.info(message)

        total_switches = sum(
            int(item["switch"])
            for item in result["records"]
        )

        st.caption(
            f"Toplam çözüm değişimi: {total_switches}"
            f" | Zaman adımı: T{step}"
        )

