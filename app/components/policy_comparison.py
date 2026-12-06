# -*- coding: utf-8 -*-

import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.services.simulation_service import run_simulation


def summarize_policy(result):

    records = result["records"]

    available = [
        row for row in records
        if row["available"]
    ]

    return {
        "policy": result["policy"],
        "total_steps": len(records),
        "available_steps": len(available),

        "switches": sum(
            bool(row["switch"])
            for row in records
        ),

        "voluntary_switches": sum(
            row["event"] == "voluntary_switch"
            for row in records
        ),

        "forced_switches": sum(
            row["event"] == "forced_switch"
            for row in records
        ),

        "total_objective": (
            math.fsum(
                row["objective"]
                for row in available
            )
            if available else None
        ),
    }


def compare_policies(
    hazard,
    scenario_name,
    algorithm,
    risk_weight,
    threshold,
):

    common = {
        "hazard": hazard,
        "scenario_name": scenario_name,
        "algorithm": algorithm,
        "risk_weight": risk_weight,
    }

    baseline = run_simulation(
        **common,
        policy_name="Always Best",
        threshold=0.0,
    )

    candidate = run_simulation(
        **common,
        policy_name="Threshold Based",
        threshold=threshold,
    )

    first = summarize_policy(baseline)
    second = summarize_policy(candidate)

    for a, b in zip(
        baseline["records"],
        candidate["records"],
        strict=True,
    ):

        if (
            a["step"] != b["step"]
            or a["intensity"] != b["intensity"]
            or a["available"] != b["available"]
        ):
            raise ValueError(
                "Policy comparison mismatch."
            )

    switches_saved = (
        first["switches"]
        - second["switches"]
    )

    reduction = (
        100.0 * switches_saved
        / first["switches"]

        if first["switches"] > 0
        else None
    )

    objective_gap = None
    relative_gap = None

    if (
        first["total_objective"] is not None
        and second["total_objective"] is not None
    ):

        objective_gap = (
            second["total_objective"]
            - first["total_objective"]
        )

        if abs(objective_gap) < 1e-8:
            objective_gap = 0.0

        if objective_gap < 0:
            raise ValueError(
                "Negative objective gap."
            )

        if first["total_objective"] > 0:

            relative_gap = (
                100.0 * objective_gap
                / first["total_objective"]
            )

        elif objective_gap == 0:

            relative_gap = 0.0

    return {
        "baseline": baseline,
        "candidate": candidate,
        "baseline_summary": first,
        "candidate_summary": second,
        "switches_saved": switches_saved,
        "switch_reduction_percent": reduction,
        "objective_gap": objective_gap,
        "relative_gap_percent": relative_gap,
        "threshold": threshold,
        "simulation_only": True,
    }


def format_percent(value):

    if value is None:
        return "—"

    return f"%{value:.3f}"


def render_policy_comparison(comparison):

    first = comparison["baseline_summary"]
    second = comparison["candidate_summary"]

    with st.container(border=True):

        st.subheader(
            "Dinamik Politika Karşılaştırması"
        )

        st.caption(
            "Aynı sentetik ağ, senaryo, algoritma "
            "ve ağırlıklar altında karşılaştırma."
        )

        a, b, c, d = st.columns(4)

        a.metric(
            "Always Best",
            first["switches"],
        )

        b.metric(
            "Threshold Based",
            second["switches"],
        )

        c.metric(
            "Değişim Azalması",
            format_percent(
                comparison["switch_reduction_percent"]
            ),
        )

        d.metric(
            "Göreli Amaç Farkı",
            format_percent(
                comparison["relative_gap_percent"]
            ),
        )

        fig = go.Figure()

        for key, color, label in (
            (
                "baseline",
                "#94a3b8",
                "Always Best",
            ),
            (
                "candidate",
                "#2dd4bf",
                "Threshold Based",
            ),
        ):

            rows = comparison[key]["records"]

            fig.add_trace(
                go.Scatter(
                    x=[
                        row["step"]
                        for row in rows
                    ],

                    y=[
                        row["objective"]
                        for row in rows
                    ],

                    mode="lines+markers",
                    name=label,

                    line=dict(
                        color=color,
                        width=3,
                    ),
                )
            )

        fig.update_layout(
            template="plotly_dark",

            paper_bgcolor="#131e30",
            plot_bgcolor="#0b1220",

            height=340,

            xaxis_title="Zaman Adımı",
            yaxis_title="Amaç Değeri",

            legend=dict(
                orientation="h",
                y=1.15,
            ),

            margin=dict(
                l=30,
                r=20,
                t=40,
                b=30,
            ),
        )

        fig.update_xaxes(
            dtick=1,
            gridcolor="#1e293b",
        )

        fig.update_yaxes(
            gridcolor="#1e293b",
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            key="live_policy_comparison",
        )

        table = pd.DataFrame([
            first,
            second,
        ]).rename(
            columns={
                "policy": "Politika",
                "total_steps": "Toplam Adım",
                "available_steps": "Çözüm Bulunan Adım",
                "switches": "Çözüm Değişimi",
                "voluntary_switches": "İsteğe Bağlı Değişim",
                "forced_switches": "Zorunlu Değişim",
                "total_objective": "Toplam Amaç Değeri",
            }
        )

        st.dataframe(
            table,
            hide_index=True,
            use_container_width=True,
        )

        if comparison["switches_saved"] > 0:

            st.success(
                f"{comparison['switches_saved']} "
                "daha az çözüm değişimi."
            )

        elif comparison["switches_saved"] < 0:

            st.warning(
                "Bu deneyde eşik tabanlı politika "
                "daha fazla çözüm değişimi üretti."
            )

        else:

            st.info(
                "Her iki politika aynı sayıda "
                "çözüm değişimi üretti."
            )
