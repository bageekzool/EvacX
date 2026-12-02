import json
from pathlib import Path

import networkx as nx
import pandas as pd

from src.heuristics import haversine_distance

from src.risk_model import RiskParameters

from src.spatial_risk import (
    SpatialRiskMapper,
    SyntheticRiskSource,
)

from src.optimization_model import (
    OptimizationConfig,
)

from src.graph_costs import enrich_graph

from src.risk_assignment import (
    apply_risk_snapshot,
    summarize_risk_snapshot,
)


PROJECT_ROOT = Path(
    __file__
).resolve().parents[1]

REPORT_DIR = (
    PROJECT_ROOT / "reports" / "tables"
)


def create_synthetic_graph():

    graph = nx.MultiDiGraph(
        crs="EPSG:4326"
    )

    size = 10
    spacing = 0.001

    for i in range(size):

        for j in range(size):

            graph.add_node(
                (i, j),
                y=i * spacing,
                x=j * spacing,
            )

    for i in range(size):

        for j in range(size):

            u = (i, j)

            neighbors = [
                (i + 1, j),
                (i, j + 1),
            ]

            for v in neighbors:

                if v not in graph:
                    continue

                first = graph.nodes[u]
                second = graph.nodes[v]

                length = haversine_distance(
                    first["y"],
                    first["x"],
                    second["y"],
                    second["x"],
                )

                graph.add_edge(
                    u, v, length=length
                )

                graph.add_edge(
                    v, u, length=length
                )

    return graph


def main():

    config = OptimizationConfig()

    baseline = enrich_graph(
        create_synthetic_graph(),
        config,
    )

    mapper = SpatialRiskMapper(
        baseline
    )

    print("=" * 65)
    print("SYNTHETIC SPATIAL RISK DEMONSTRATION")
    print("=" * 65)

    print(json.dumps(
        mapper.summary(),
        indent=4,
    ))

    assert baseline.number_of_nodes() == 100

    assert baseline.number_of_edges() == 360

    results = []

    previous_risks = None
    previous_summary = None

    for radius in [100, 200, 300, 400, 500]:

        source = SyntheticRiskSource(
            latitude=0.0045,
            longitude=0.0045,
            parameters=RiskParameters(
                radius_m=radius,
                intensity=1.0,
            ),
        )

        risks = mapper.calculate_edge_risks(
            [source]
        )

        snapshot = apply_risk_snapshot(
            baseline,
            config,
            edge_risks=risks,
        )

        summary = summarize_risk_snapshot(
            snapshot
        )

        summary["radius_m"] = radius

        assert summary["total_edges"] == 360

        assert all(
            0 <= value <= 1
            for value in risks.values()
        )

        if previous_risks is not None:

            for edge in risks:

                assert risks[edge] >= (
                    previous_risks[edge] - 1e-12
                )

            assert summary["affected_edges"] >= (
                previous_summary["affected_edges"]
            )

            assert summary["infeasible_edges"] >= (
                previous_summary["infeasible_edges"]
            )

        results.append(summary)

        previous_risks = risks

        previous_summary = summary

        print(
            f"Radius={radius:3d} m | "
            f"Affected={summary['affected_edges']:3d} | "
            f"Infeasible={summary['infeasible_edges']:3d} | "
            f"Mean risk={summary['mean_risk']:.6f}"
        )

    for _, _, _, data in baseline.edges(
        keys=True,
        data=True,
    ):

        assert data["risk"] == 0.0
        assert data["feasible"] is True

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR
        / "spatial_risk_demo_results.csv"
    )

    json_path = (
        REPORT_DIR
        / "spatial_risk_demo_summary.json"
    )

    pd.DataFrame(
        results
    ).to_csv(
        csv_path,
        index=False,
    )

    output = {
        "network_type": "synthetic_grid",
        "mapper": mapper.summary(),
        "scenarios": results,
        "baseline_preserved": True,
        "monotonicity_checks_passed": True,
        "demonstration_passed": True,
    }

    with json_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
        )

    print("\nSaved:", csv_path)
    print("Saved:", json_path)

    print(
        "\nSpatial risk demonstration: PASSED"
    )


if __name__ == "__main__":
    main()