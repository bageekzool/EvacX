import json
import math

import networkx as nx

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
)

from src.risk_assignment import (
    apply_risk_snapshot,
    summarize_risk_snapshot,
)

from src.dijkstra import dijkstra_search
from src.astar import astar_search


def main():

    config = OptimizationConfig()

    raw_graph = nx.MultiDiGraph()

    edges = [
        ("S", "A", 100.0),
        ("A", "Q", 100.0),
        ("S", "B", 100.0),
        ("B", "C", 100.0),
        ("C", "Q", 100.0),
    ]

    for u, v, length in edges:

        raw_graph.add_edge(
            u, v, length=length
        )

    baseline = enrich_graph(
        raw_graph,
        config,
    )

    parameters = RiskParameters(
        radius_m=300.0,
        intensity=1.0,
    )

    # Abstract distances for a synthetic test fixture.
    synthetic_distances = {
        ("S", "A", 0): 90.0,
        ("A", "Q", 0): 90.0,
        ("S", "B", 0): 270.0,
        ("B", "C", 0): 270.0,
        ("C", "Q", 0): 270.0,
    }

    edge_risks = {
        edge: calculate_spatial_risk(
            distance,
            parameters,
        )
        for edge, distance in (
            synthetic_distances.items()
        )
    }

    snapshot = apply_risk_snapshot(
        baseline,
        config,
        edge_risks=edge_risks,
    )

    print("=" * 65)
    print("SYNTHETIC RISK ASSIGNMENT DEMO")
    print("=" * 65)

    print("\nSNAPSHOT SUMMARY")

    print(json.dumps(
        summarize_risk_snapshot(snapshot),
        indent=4,
    ))

    print("\nEDGE COSTS")

    for u, v, key, data in snapshot.edges(
        keys=True,
        data=True,
    ):

        print(
            f"{u} -> {v} | "
            f"Risk: {data['risk']:.2f} | "
            f"Cost: {data['combined_cost']:.2f} | "
            f"Feasible: {data['feasible']}"
        )

    baseline_result = dijkstra_search(
        baseline, "S", "Q"
    )

    risk_dijkstra = dijkstra_search(
        snapshot, "S", "Q"
    )

    risk_astar = astar_search(
        snapshot, "S", "Q"
    )

    print("\nBASELINE RESULT")

    print(
        "Path:",
        baseline_result.node_path,
    )

    print(
        "Objective:",
        baseline_result.total_combined_cost,
    )

    print("\nRISK-AWARE DIJKSTRA RESULT")

    print(
        "Path:",
        risk_dijkstra.node_path,
    )

    print(
        "Objective:",
        risk_dijkstra.total_combined_cost,
    )

    print("\nRISK-AWARE A* RESULT")

    print(
        "Path:",
        risk_astar.node_path,
    )

    print(
        "Objective:",
        risk_astar.total_combined_cost,
    )

    assert baseline_result.found
    assert risk_dijkstra.found
    assert risk_astar.found

    assert baseline_result.node_path == [
        "S", "A", "Q"
    ]

    assert risk_dijkstra.node_path == [
        "S", "B", "C", "Q"
    ]

    assert risk_astar.node_path == [
        "S", "B", "C", "Q"
    ]

    assert math.isclose(
        risk_dijkstra.total_combined_cost,
        1.38,
        abs_tol=1e-9,
    )

    assert math.isclose(
        risk_astar.total_combined_cost,
        1.38,
        abs_tol=1e-9,
    )

    for _, _, _, data in baseline.edges(
        keys=True,
        data=True,
    ):

        assert data["risk"] == 0.0

    print(
        "\nRisk assignment integration: PASSED"
    )


if __name__ == "__main__":
    main()