import json
from pathlib import Path

import pandas as pd

from src.graph_costs import load_enriched_graph
from src.multi_scenario_loader import load_all_scenarios

from app.services.network_simulation import (
    run_network_simulation,
)


ROOT = Path(__file__).resolve().parents[1]

GRAPH_PATH = (
    ROOT
    / "data"
    / "processed"
    / "kirsehir_city_v2_baseline.graphml"
)

OUTPUT = ROOT / "reports" / "tables"


def main():

    print("=" * 70)
    print("M4.2.5a - NETWORK SIMULATION VALIDATION")
    print("=" * 70)

    graph = load_enriched_graph(GRAPH_PATH)

    assert graph.number_of_nodes() == 3960
    assert graph.number_of_edges() == 11271

    scenarios = load_all_scenarios()

    rows = []

    for scenario_id in scenarios:

        for threshold in (0.0, 0.05):

            result = run_network_simulation(
                reference_graph=graph,
                scenario_id=scenario_id,
                risk_weight=0.6,
                threshold=threshold,
                seed=42,
            )

            assert len(result["records"]) == 7

            for record in result["records"]:

                rows.append({
                    "scenario_id": scenario_id,
                    "threshold": threshold,
                    **record,
                })

            print(
                scenario_id,
                "| Threshold:", threshold,
                "| PASS",
            )

    table = pd.DataFrame(rows)

    assert len(table) == 84

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    table.to_csv(
        OUTPUT / "network_simulation_results.csv",
        index=False,
    )

    summary = {
        "stage": "M4.2.5a",
        "simulation_only": True,
        "reference_topology_used": True,
        "abstract_network": True,

        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),

        "scenarios": len(scenarios),
        "policy_configurations": 2,
        "simulation_frames": len(table),
        "search_evaluations": len(table) * 2,

        "available_frames": int(
            table["available"].sum()
        ),

        "total_switches": int(
            table["switch"].sum()
        ),

        "geographic_routing": False,
        "physical_hazard_model": False,
        "validation_failures": 0,
        "validation_passed": True,
    }

    path = OUTPUT / "network_simulation_summary.json"

    path.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nNetwork simulation validation: PASSED")


if __name__ == "__main__":
    main()