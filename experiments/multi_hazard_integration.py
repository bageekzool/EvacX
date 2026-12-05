import json
import math
from pathlib import Path

import networkx as nx
import pandas as pd

from src.multi_hazard_engine import (
    MultiHazardEngine,
    MultiHazardConfig,
)

from src.multi_scenario_loader import (
    load_all_scenarios,
)

from src.optimization_model import (
    load_optimization_config,
)

from src.graph_costs import enrich_graph
from src.risk_assignment import apply_risk_snapshot


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-8


def require(condition, message):

    if not condition:
        raise ValueError(message)


def create_test_graph():

    graph = nx.MultiDiGraph()

    # Abstract network without real coordinates.
    edges = [
        ("A", "B", 0, 100.0, 0.0),
        ("A", "B", 1, 120.0, 50.0),
        ("B", "C", 0, 100.0, 100.0),
        ("A", "D", 0, 150.0, 150.0),
        ("D", "C", 0, 150.0, 200.0),
        ("C", "E", 0, 100.0, 250.0),
        ("D", "E", 0, 180.0, 300.0),
    ]

    distances = {}

    for u, v, key, length, sample in edges:

        graph.add_edge(
            u,
            v,
            key=key,
            length=length,
        )

        distances[(u, v, key)] = sample

    return graph, distances


def independent_risk(
    hazard_type,
    distance,
    intensity,
    radius,
    shape,
):

    base = max(
        0.0,
        1.0 - distance / radius,
    )

    if hazard_type == "synthetic_fire":
        return intensity * base

    if hazard_type == "synthetic_flood":
        return intensity * base ** shape

    raise ValueError("Unknown hazard.")


def main():

    print("=" * 70)
    print("M4.1.3 - MULTI-HAZARD INTEGRATION")
    print("=" * 70)

    config = load_optimization_config()

    model_config = MultiHazardConfig(
        radius_m=300.0,
        flood_shape=2.0,
    )

    engine = MultiHazardEngine(model_config)

    graph, distances = create_test_graph()

    baseline = enrich_graph(graph, config)

    baseline_attributes = {
        (u, v, key): dict(data)
        for u, v, key, data
        in baseline.edges(
            keys=True, data=True
        )
    }

    scenarios = load_all_scenarios()

    require(
        len(scenarios) == 6,
        "Unexpected scenario count.",
    )

    rows = []

    frame_count = 0
    max_risk_error = 0.0
    max_cost_error = 0.0

    for scenario in scenarios.values():

        scenario_frames = 0

        for frame in engine.iter_frames(
            scenario,
            distances,
        ):

            snapshot = apply_risk_snapshot(
                baseline,
                config,
                edge_risks=frame["risk_values"],
            )

            for edge, sample_distance in (
                distances.items()
            ):

                u, v, key = edge
                data = snapshot[u][v][key]

                reference_risk = independent_risk(
                    scenario.hazard_type,
                    sample_distance,
                    frame["intensity"],
                    model_config.radius_m,
                    model_config.flood_shape,
                )

                risk_error = abs(
                    data["risk"] - reference_risk
                )

                require(
                    risk_error <= TOL,
                    "Risk calculation mismatch.",
                )

                normalized_distance = (
                    data["length"]
                    / config.distance_reference_m
                )

                reference_cost = (
                    config.distance_weight
                    * normalized_distance
                    + config.risk_weight
                    * normalized_distance
                    * reference_risk
                )

                cost_error = abs(
                    data["combined_cost"]
                    - reference_cost
                )

                require(
                    cost_error <= TOL,
                    "Objective calculation mismatch.",
                )

                expected_feasible = (
                    data["is_open"] is True
                    and reference_risk
                    <= config.maximum_edge_risk
                )

                require(
                    data["feasible"]
                    == expected_feasible,
                    "Feasibility mismatch.",
                )

                max_risk_error = max(
                    max_risk_error,
                    risk_error,
                )

                max_cost_error = max(
                    max_cost_error,
                    cost_error,
                )

                rows.append({
                    "scenario_id":
                        scenario.scenario_id,

                    "hazard_type":
                        scenario.hazard_type,

                    "model_name":
                        frame["model_name"],

                    "step":
                        frame["step"],

                    "intensity":
                        frame["intensity"],

                    "u": u,
                    "v": v,
                    "key": key,

                    "sample_distance_m":
                        sample_distance,

                    "risk":
                        data["risk"],

                    "combined_cost":
                        data["combined_cost"],

                    "feasible":
                        data["feasible"],

                    "risk_error":
                        risk_error,

                    "cost_error":
                        cost_error,

                    "validation_passed": True,
                })

            frame_count += 1
            scenario_frames += 1

        require(
            scenario_frames == 7,
            "Unexpected timeline length.",
        )

        print(
            f"{scenario.scenario_id}: "
            f"{scenario_frames} frames | PASS"
        )

    # Check that the original graph was not modified.
    for edge, expected in baseline_attributes.items():

        u, v, key = edge

        require(
            dict(baseline[u][v][key]) == expected,
            "Baseline graph was modified.",
        )

    table = pd.DataFrame(rows)

    require(frame_count == 42, "Invalid frame count.")
    require(len(table) == 294, "Invalid record count.")

    require(
        not table.duplicated([
            "scenario_id",
            "step",
            "u",
            "v",
            "key",
        ]).any(),
        "Duplicate records.",
    )

    require(
        math.isfinite(max_cost_error),
        "Nonfinite error.",
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    table.to_csv(
        REPORT_DIR / "multi_hazard_integration.csv",
        index=False,
    )

    summary = {
        "stage": "M4.1.3",
        "simulation_only": True,

        "hazard_types": 2,
        "risk_models": 2,
        "scenarios": len(scenarios),

        "synthetic_nodes":
            baseline.number_of_nodes(),

        "synthetic_edges":
            baseline.number_of_edges(),

        "total_frames": frame_count,
        "edge_evaluations": len(table),

        "maximum_risk_error":
            max_risk_error,

        "maximum_cost_error":
            max_cost_error,

        "baseline_preserved": True,
        "parallel_edges_tested": True,

        "synthetic_graph_integration_tested": True,
        "real_road_integration_tested": False,
        "physical_hazard_model": False,
        "vehicle_movement_simulated": False,

        "validation_failures": 0,
        "integration_passed": True,
    }

    output = (
        REPORT_DIR
        / "multi_hazard_integration_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nMulti-hazard integration: PASSED")


if __name__ == "__main__":
    main()