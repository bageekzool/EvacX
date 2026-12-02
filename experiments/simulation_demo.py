import json

from pathlib import Path
from time import perf_counter

import networkx as nx
import pandas as pd

from src.graph_costs import enrich_graph

from src.optimization_model import (
    OptimizationConfig,
)

from src.scenario_loader import load_scenarios

from src.simulation_engine import SimulationEngine

from experiments.spatial_risk_demo import (
    create_synthetic_graph,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = (
    PROJECT_ROOT / "reports" / "tables"
)


def main():

    config = OptimizationConfig()

    baseline = enrich_graph(
        create_synthetic_graph(),
        config,
    )

    original = baseline.copy()

    scenarios = load_scenarios()

    engine = SimulationEngine(
        baseline_graph=baseline,
        config=config,
        center_latitude=0.0045,
        center_longitude=0.0045,
        radius_m=300.0,
    )

    print("=" * 70)
    print("SYNTHETIC TEMPORAL SIMULATION")
    print("=" * 70)

    print(json.dumps(
        engine.summary(),
        indent=4,
    ))

    records = []

    scenario_summaries = []

    for scenario in scenarios.values():

        print(
            "\nSCENARIO:",
            scenario.scenario_id,
        )

        print("-" * 70)

        scenario_records = []

        timeline = scenario.create_timeline()

        for frame in timeline.frames():

            start = perf_counter()

            snapshot = engine.create_snapshot(
                scenario,
                frame.step,
            )

            elapsed_ms = (
                perf_counter() - start
            ) * 1000

            assert set(
                snapshot.graph.nodes()
            ) == set(baseline.nodes())

            assert set(
                snapshot.graph.edges(keys=True)
            ) == set(
                baseline.edges(keys=True)
            )

            assert snapshot.statistics[
                "total_edges"
            ] == 360

            record = snapshot.to_record()

            record["snapshot_runtime_ms"] = (
                elapsed_ms
            )

            records.append(record)

            scenario_records.append(record)

            print(
                f"Step={snapshot.step} | "
                f"I={snapshot.intensity:.2f} | "
                f"Affected={record['affected_edges']:3d} | "
                f"Infeasible={record['infeasible_edges']:3d} | "
                f"Mean risk={record['mean_risk']:.6f}"
            )

        scenario_summary = {
            "scenario_id":
                scenario.scenario_id,

            "number_of_steps":
                len(scenario_records),

            "maximum_affected_edges": max(
                row["affected_edges"]
                for row in scenario_records
            ),

            "maximum_infeasible_edges": max(
                row["infeasible_edges"]
                for row in scenario_records
            ),

            "maximum_mean_risk": max(
                row["mean_risk"]
                for row in scenario_records
            ),

            "mean_snapshot_runtime_ms": (
                sum(
                    row["snapshot_runtime_ms"]
                    for row in scenario_records
                )
                / len(scenario_records)
            ),
        }

        scenario_summaries.append(
            scenario_summary
        )

    assert len(records) == 21

    assert nx.utils.graphs_equal(
        baseline,
        original,
    )

    assert nx.utils.graphs_equal(
        engine.baseline_graph(),
        original,
    )

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR
        / "simulation_demo_results.csv"
    )

    json_path = (
        REPORT_DIR
        / "simulation_demo_summary.json"
    )

    pd.DataFrame(records).to_csv(
        csv_path,
        index=False,
    )

    summary = {
        "network_type": "synthetic_grid",
        "scenario_count": len(scenarios),
        "total_snapshots": len(records),
        "network_nodes":
            baseline.number_of_nodes(),
        "network_edges":
            baseline.number_of_edges(),
        "baseline_preserved": True,
        "topology_preserved": True,
        "simulation_only": True,
        "scenarios": scenario_summaries,
        "simulation_passed": True,
    }

    with json_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL SUMMARY")

    print(json.dumps(
        summary,
        indent=4,
    ))

    print("\nSaved:", csv_path)

    print("Saved:", json_path)

    print("\nTemporal simulation: PASSED")


if __name__ == "__main__":
    main()