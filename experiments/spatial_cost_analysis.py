import json
import math
import statistics

from pathlib import Path

from app.components.map_view import (
    load_reference_graph,
    get_graph_bounds,
    get_edge_coordinates,
)

from src.spatial_risk_field import SpatialRiskField

from src.multi_scenario_loader import load_all_scenarios

from src.optimization_model import (
    load_optimization_config,
    calculate_edge_cost,
)

from dataclasses import replace


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT / "reports" / "tables"
    / "spatial_cost_analysis.json"
)

RADIUS = 600.0

RISK_WEIGHTS = (0.2, 0.6, 0.8)


def main():

    graph = load_reference_graph()

    config = load_optimization_config()

    scenarios = load_all_scenarios()

    bounds = get_graph_bounds(graph)

    center = (
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    )

    field = SpatialRiskField(
        latitude=center[0],
        longitude=center[1],
        radius_m=RADIUS,
        flood_shape=2.0,
    )

    samples = []

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        coords = get_edge_coordinates(
            graph, u, v, data
        )

        first = coords[0]
        last = coords[-1]

        samples.append((
            float(data["length"]),
            (first[0] + last[0]) / 2,
            (first[1] + last[1]) / 2,
        ))

    records = []

    evaluations = 0

    for scenario_id, scenario in scenarios.items():

        for frame in scenario.create_timeline().frames():

            values = [
                (
                    length,
                    field.evaluate(
                        latitude=latitude,
                        longitude=longitude,
                        hazard_type=scenario.hazard_type,
                        intensity=frame.intensity,
                    ),
                )

                for length, latitude, longitude
                in samples
            ]

            risks = [
                risk for _, risk in values
            ]

            affected = sum(
                risk > 0
                for risk in risks
            )

            assert all(
                0 <= risk <= 1
                for risk in risks
            )

            if frame.intensity == 0:
                assert affected == 0

            for weight in RISK_WEIGHTS:

                current_config = replace(
                    config,
                    risk_weight=weight,
                    distance_weight=1.0 - weight,
                )

                costs = []

                for length, risk in values:

                    cost = calculate_edge_cost(
                        length,
                        risk,
                        current_config,
                    )

                    assert math.isfinite(cost)
                    assert cost >= 0

                    costs.append(cost)

                    evaluations += 1

                records.append({
                    "scenario_id": scenario_id,
                    "step": frame.step,
                    "intensity": frame.intensity,
                    "risk_weight": weight,
                    "distance_weight": 1.0 - weight,
                    "total_samples": len(values),
                    "affected_samples": affected,
                    "mean_risk": statistics.mean(risks),
                    "maximum_risk": max(risks),
                    "mean_edge_cost": statistics.mean(costs),
                    "minimum_edge_cost": min(costs),
                    "maximum_edge_cost": max(costs),
                })

            print(
                scenario_id,
                f"T{frame.step}",
                f"Affected={affected}",
                "PASS",
                flush=True,
            )

    assert len(records) == 126

    summary = {
        "experiment": "spatial_cost_analysis",
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "scenarios": len(scenarios),
        "temporal_frames": 42,
        "weight_combinations": 3,
        "evaluated_snapshots": len(records),
        "cost_evaluations": evaluations,
        "risk_model": "shared_spatial_risk_field",
        "simulation_only": True,
        "individual_routes_exported": False,
        "validation_passed": True,
        "records": records,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("=" * 60)
    print("SPATIAL COST ANALYSIS")
    print("=" * 60)

    print(json.dumps(
        {
            key: value
            for key, value in summary.items()
            if key != "records"
        },
        indent=2,
    ))

    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
