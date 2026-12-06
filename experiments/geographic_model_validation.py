import json
import math
from pathlib import Path

from app.components.map_view import (
    load_reference_graph,
    get_graph_bounds,
)

from app.components.geographic_risk_layer import (
    create_geographic_risk_layer,
)

from src.multi_scenario_loader import load_all_scenarios


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT
    / "reports"
    / "tables"
    / "geographic_model_validation.json"
)


def main():

    graph = load_reference_graph()

    bounds = get_graph_bounds(graph)

    center = (
        (bounds[0][0] + bounds[1][0]) / 2,
        (bounds[0][1] + bounds[1][1]) / 2,
    )

    scenarios = load_all_scenarios()

    edge_count = graph.number_of_edges()

    records = []

    for scenario_id, scenario in scenarios.items():

        timeline = scenario.create_timeline()

        for frame in timeline.frames():

            layer, counts = create_geographic_risk_layer(
                graph=graph,
                center=center,
                hazard_type=scenario.hazard_type,
                radius_m=600.0,
                intensity=frame.intensity,
            )

            assert sum(counts.values()) == edge_count

            assert all(
                isinstance(value, int) and value >= 0
                for value in counts.values()
            )

            assert math.isfinite(frame.intensity)

            if frame.intensity == 0:

                assert counts["normal"] == edge_count

            affected = edge_count - counts["normal"]

            record = {
                "scenario_id": scenario_id,
                "hazard_type": scenario.hazard_type,
                "step": frame.step,
                "intensity": frame.intensity,
                "total_edges": edge_count,
                "affected_edges": affected,
                "affected_percent": (
                    100 * affected / edge_count
                ),
                "display_counts": counts,
                "validation_passed": True,
            }

            records.append(record)

            print(
                scenario_id,
                f"T{frame.step}",
                f"I={frame.intensity:.2f}",
                f"Affected={affected}",
                "PASS",
            )

    assert len(scenarios) == 6
    assert len(records) == 42

    summary = {
        "nodes": graph.number_of_nodes(),
        "edges": edge_count,
        "scenarios": len(scenarios),
        "validated_frames": len(records),
        "edge_display_evaluations": (
            len(records) * edge_count
        ),
        "failed_frames": 0,
        "simulation_only": True,
        "geographic_display_validated": True,
        "geographic_routing_validated": False,
        "records": records,
    }

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 60)
    print("GEOGRAPHIC MODEL VALIDATION")
    print("=" * 60)
    print("Scenarios:", len(scenarios))
    print("Validated frames:", len(records))
    print(
        "Edge display evaluations:",
        len(records) * edge_count,
    )
    print("Failed frames: 0")
    print("Validation: PASSED")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
