import json
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[2]

RESULTS = ROOT / "docs" / "m4_3_results"

R7_RESULTS = ROOT / "docs" / "m4_1_r7_results"


def read_result(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def render_final_analysis():

    st.subheader("Performans Analizi")

    scale = read_result(
        RESULTS / "unified_scale_benchmark.json"
    )

    dynamic = read_result(
        R7_RESULTS / "geographic_dynamic_benchmark.json"
    )

    integer = read_result(
        RESULTS / "integer_programming_validation.json"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Problem Ölçeği", scale["problem_scales"])

    col2.metric(
        "Dinamik Arama",
        dynamic["validated_searches"],
    )

    col3.metric(
        "Maksimum Amaç Değeri Hatası",
        f'{dynamic["maximum_objective_error"]:.2e}',
    )

    st.divider()

    st.markdown("#### Algoritma Karşılaştırması")

    rows = []

    for name, values in dynamic["algorithms"].items():

        rows.append({
            "Algoritma": name,
            "Ortalama Süre (ms)": round(
                values["mean_runtime_ms"], 3
            ),
            "Genişletilen Düğüm": round(
                values["mean_expanded_nodes"], 2
            ),
            "Başarılı Arama":
                values["successful_searches"],
        })

    df = pd.DataFrame(rows)

    st.dataframe(df, hide_index=True)

    st.bar_chart(
        df.set_index("Algoritma")[
            ["Genişletilen Düğüm"]
        ],
        height=230,
        y_label="Ortalama düğüm sayısı",
    )

    st.caption(
        "Dinamik deneyler: sentetik, "
        "mekânsal olmayan risk değerleri."
    )

    st.divider()

    st.markdown("#### Problem Ölçeği Analizi")

    labels = {
        "small": "Küçük",
        "medium": "Orta",
        "large": "Büyük",
    }

    rows = []

    for item in scale["records"]:

        rows.append({
            "Ölçek": labels[item["scale"]],
            "Düğüm": item["nodes"],
            "Kenar": item["edges"],
            "Dijkstra (ms)": round(
                item["algorithms"]["Dijkstra"][
                    "mean_runtime_ms"
                ], 3
            ),
            "A* (ms)": round(
                item["algorithms"]["A*"][
                    "mean_runtime_ms"
                ], 3
            ),
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
    )

    st.caption(
        "Başlangıç risk değerleri sıfırdır. "
        "Küçük ağda A* sezgisel değeri sıfırdır."
    )

    st.divider()

    st.markdown("#### Tam Sayılı Programlama")

    rows = []

    for item in integer["records"]:

        rows.append({
            "Afet": (
                "Yangın"
                if item["hazard"] == "synthetic_fire"
                else "Sel"
            ),
            "Risk Şiddeti": item["intensity"],
            "MILP": round(
                item["integer_programming"]["objective"], 4
            ),
            "Dijkstra": round(
                item["dijkstra_objective"], 4
            ),
            "A*": round(
                item["astar_objective"], 4
            ),
            "MIP Gap":
                item["integer_programming"]["mip_gap"],
        })

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
    )

    st.caption(
        "Kontrollü küçük sentetik ağ üzerinde "
        "SciPy / HiGHS ile matematiksel doğrulama."
    )

    st.divider()

    st.markdown("#### Karar Politikaları")

    candidates = [
        ROOT / "docs" / "m4_1_results"
        / "final_simulation_overall.csv",

        ROOT / "reports" / "tables"
        / "final_simulation_overall.csv",
    ]

    policy_path = next(
        (path for path in candidates if path.exists()),
        None,
    )

    if policy_path is not None:

        policy_df = pd.read_csv(policy_path)

        st.dataframe(
            policy_df,
            hide_index=True,
            height=180,
        )

        st.caption(
            "Kontrollü sentetik ağ deneyinde "
            "karar politikalarının karşılaştırılması."
        )

    else:

        st.info(
            "Karar politikası sonuç dosyası bulunamadı."
        )
