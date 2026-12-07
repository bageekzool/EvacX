import json
import math
from pathlib import Path

import numpy as np

from scipy.optimize import (
    milp,
    Bounds,
    LinearConstraint,
)

from experiments.multi_hazard_integration import (
    create_test_graph,
)

from src.optimization_model import (
    load_optimization_config,
)

from src.graph_costs import enrich_graph
from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search

from src.multi_hazard_engine import (
    MultiHazardConfig,
    MultiHazardEngine,
)


OUTPUT = Path(
    "reports/tables/integer_programming_validation.json"
)


def solve_integer_model(graph, source, target):

    nodes = list(graph.nodes)
    edges = list(graph.edges(keys=True, data=True))

    node_index = {
        node: i
        for i, node in enumerate(nodes)
    }

    costs = np.array([
        data["combined_cost"]
        for _, _, _, data in edges
    ], dtype=float)

    upper = np.array([
        float(data["feasible"])
        for _, _, _, data in edges
    ])

    matrix = np.zeros(
        (len(nodes), len(edges))
    )

    balance = np.zeros(len(nodes))

    balance[node_index[source]] = 1
    balance[node_index[target]] = -1

    for j, (u, v, key, data) in enumerate(edges):

        matrix[node_index[u], j] += 1
        matrix[node_index[v], j] -= 1

    result = milp(
        c=costs,
        integrality=np.ones(
            len(edges), dtype=int
        ),
        bounds=Bounds(
            np.zeros(len(edges)),
            upper,
        ),
        constraints=LinearConstraint(
            matrix,
            balance,
            balance,
        ),
        options={
            "mip_rel_gap": 0.0,
        },
    )

    assert result.success, result.message
    assert result.status == 0

    selected = [
        [str(u), str(v), key]
        for (u, v, key, _), value
        in zip(edges, result.x)
        if value > 0.5
    ]

    assert np.allclose(
        matrix @ result.x,
        balance,
        atol=1e-7,
    )

    assert np.allclose(
        result.x,
        np.round(result.x),
        atol=1e-7,
    )

    return {
        "objective": float(result.fun),
        "selected_edges": selected,
        "solver_status": int(result.status),
        "mip_gap": float(result.mip_gap),
    }


def main():

    graph, distances = create_test_graph()

    config = load_optimization_config()

    baseline = enrich_graph(graph, config)

    engine = MultiHazardEngine(
        MultiHazardConfig(
            radius_m=300.0,
            flood_shape=2.0,
        )
    )

    records = []

    for hazard in (
        "synthetic_fire",
        "synthetic_flood",
    ):

        for intensity in (
            0.0,
            0.5,
            1.0,
        ):

            risks = {
                edge: engine.evaluate_risk(
                    hazard_type=hazard,
                    distance_m=distance,
                    intensity=intensity,
                )

                for edge, distance
                in distances.items()
            }

            snapshot = apply_risk_snapshot(
                baseline,
                config,
                edge_risks=risks,
            )

            integer_result = solve_integer_model(
                snapshot, "A", "E"
            )

            dijkstra = dijkstra_search(
                snapshot, "A", "E"
            )

            astar = astar_search(
                snapshot, "A", "E"
            )

            assert dijkstra.found
            assert astar.found

            reference = integer_result["objective"]

            assert math.isclose(
                dijkstra.total_combined_cost,
                reference,
                abs_tol=1e-8,
            )

            assert math.isclose(
                astar.total_combined_cost,
                reference,
                abs_tol=1e-8,
            )

            records.append({
                "hazard": hazard,
                "intensity": intensity,
                "integer_programming": integer_result,
                "dijkstra_objective":
                    dijkstra.total_combined_cost,
                "astar_objective":
                    astar.total_combined_cost,
                "validation_passed": True,
            })

            print(
                hazard,
                f"I={intensity:.1f}",
                f"MILP={reference:.6f}",
                f"Dijkstra={dijkstra.total_combined_cost:.6f}",
                f"A*={astar.total_combined_cost:.6f}",
                "PASS",
            )

    summary = {
        "model": "binary_integer_linear_programming",
        "solver": "SciPy milp / HiGHS",
        "simulation_only": True,
        "synthetic_graph": True,
        "test_cases": len(records),
        "optimization_methods": 3,
        "total_solves": len(records) * 3,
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
    print("INTEGER PROGRAMMING VALIDATION")
    print("Test cases:", len(records))
    print("Optimization methods: 3")
    print("Total solves:", len(records) * 3)
    print("Validation: PASSED")
    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
