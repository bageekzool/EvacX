import json
import math

from pathlib import Path
from time import perf_counter

import networkx as nx
import pandas as pd

from src.optimization_model import (
    load_optimization_config,
)

from src.risk_model import RiskParameters

from src.spatial_risk import (
    SpatialRiskMapper,
    SyntheticRiskSource,
)

from src.risk_assignment import (
    apply_risk_snapshot,
    summarize_risk_snapshot,
)

from src.graph_costs import (
    create_feasible_graph,
)

from src.heuristic_cache import GeographicCache

from src.dijkstra import dijkstra_search
from src.astar import astar_search

from experiments.baseline_benchmark import (
    load_baseline_graph,
    generate_test_pairs,
    validate_route,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

NUMBER_OF_PAIRS = 30

RADII = [0, 100, 250, 500, 750]


def validate_snapshot(graph, baseline, config):

    assert set(graph.nodes()) == set(
        baseline.nodes()
    )

    assert set(graph.edges(keys=True)) == set(
        baseline.edges(keys=True)
    )

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        original = baseline[u][v][key]

        assert data["length"] == original["length"]

        risk = float(data["risk"])

        assert 0.0 <= risk <= 1.0

        distance_cost = (
            float(data["length"])
            / config.distance_reference_m
        )

        risk_cost = distance_cost * risk

        combined_cost = (
            config.distance_weight * distance_cost
            + config.risk_weight * risk_cost
        )

        expected_feasible = (
            data["is_open"]
            and risk <= config.maximum_edge_risk
        )

        assert data["feasible"] is expected_feasible

        assert math.isclose(
            data["distance_cost"],
            distance_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )

        assert math.isclose(
            data["risk_cost"],
            risk_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )

        assert math.isclose(
            data["combined_cost"],
            combined_cost,
            rel_tol=1e-9,
            abs_tol=1e-9,
        )


def main():

    config = load_optimization_config()

    baseline = load_baseline_graph()

    original = baseline.copy()

    mapper = SpatialRiskMapper(baseline)

    cache = GeographicCache(baseline)

    assert cache.valid

    assert cache.is_compatible(baseline)

    pairs = generate_test_pairs(baseline)[
        :NUMBER_OF_PAIRS
    ]

    assert len(pairs) == NUMBER_OF_PAIRS

    # Abstract experimental center derived
    # from the network coordinate bounds.
    coordinates = list(
        mapper.node_coordinates.values()
    )

    latitudes = [point[0] for point in coordinates]

    longitudes = [point[1] for point in coordinates]

    center_lat = (
        min(latitudes) + max(latitudes)
    ) / 2

    center_lon = (
        min(longitudes) + max(longitudes)
    ) / 2

    scenario_rows = []

    search_rows = []

    previous_risks = None

    print("=" * 70)
    print("SYNTHETIC RISK MODEL BENCHMARK")
    print("=" * 70)

    print("Nodes:", baseline.number_of_nodes())
    print("Edges:", baseline.number_of_edges())
    print("OD pairs:", len(pairs))
    print("Scenarios:", len(RADII))

    for scenario_id, radius in enumerate(RADII):

        if radius == 0:

            sources = []

        else:

            sources = [
                SyntheticRiskSource(
                    latitude=center_lat,
                    longitude=center_lon,
                    parameters=RiskParameters(
                        radius_m=radius,
                        intensity=1.0,
                    ),
                )
            ]

        start = perf_counter()

        risks = mapper.calculate_edge_risks(
            sources
        )

        risk_mapping_ms = (
            perf_counter() - start
        ) * 1000

        start = perf_counter()

        snapshot = apply_risk_snapshot(
            baseline,
            config,
            edge_risks=risks,
        )

        snapshot_update_ms = (
            perf_counter() - start
        ) * 1000

        validate_snapshot(
            snapshot,
            baseline,
            config,
        )

        assert cache.is_compatible(snapshot)

        if previous_risks is not None:

            for edge, risk in risks.items():

                assert risk >= (
                    previous_risks[edge] - 1e-12
                )

        previous_risks = risks

        feasible = create_feasible_graph(
            snapshot
        )

        scenario = summarize_risk_snapshot(
            snapshot
        )

        scenario.update({
            "scenario_id": scenario_id,
            "radius_m": radius,
            "risk_mapping_ms": risk_mapping_ms,
            "snapshot_update_ms": snapshot_update_ms,
        })

        reachable_pairs = 0
        unreachable_pairs = 0

        for case_id, (source, target) in enumerate(
            pairs, start=1
        ):

            try:

                reference = nx.dijkstra_path_length(
                    feasible,
                    source,
                    target,
                    weight="combined_cost",
                )

                expected_found = True

                reachable_pairs += 1

            except nx.NetworkXNoPath:

                reference = None

                expected_found = False

                unreachable_pairs += 1

            algorithms = [
                (
                    "Dijkstra",
                    lambda: dijkstra_search(
                        snapshot, source, target
                    ),
                ),
                (
                    "A* Original",
                    lambda: astar_search(
                        snapshot, source, target
                    ),
                ),
                (
                    "A* Cached",
                    lambda: astar_search(
                        snapshot,
                        source,
                        target,
                        geographic_cache=cache,
                    ),
                ),
            ]

            # Rotate execution order.
            offset = (
                scenario_id + case_id
            ) % len(algorithms)

            algorithms = (
                algorithms[offset:]
                + algorithms[:offset]
            )

            for name, search in algorithms:

                result = search()

                assert result.found == expected_found

                objective_error = None

                if expected_found:

                    assert validate_route(
                        snapshot,
                        result,
                        source,
                        target,
                    )

                    objective_error = abs(
                        result.total_combined_cost
                        - reference
                    )

                    assert math.isclose(
                        result.total_combined_cost,
                        reference,
                        rel_tol=1e-9,
                        abs_tol=1e-9,
                    )

                    for edge in result.edge_path:

                        u, v, key = edge

                        data = snapshot[u][v][key]

                        assert data["is_open"] is True

                        assert data["risk"] <= (
                            config.maximum_edge_risk
                        )

                else:

                    assert result.node_path == []
                    assert result.edge_path == []

                search_rows.append({
                    "scenario_id": scenario_id,
                    "radius_m": radius,
                    "case_id": case_id,
                    "algorithm": name,
                    "found": result.found,
                    "reference_cost": reference,
                    "objective_cost":
                        result.total_combined_cost,
                    "objective_error":
                        objective_error,
                    "distance_m":
                        result.total_distance_m,
                    "maximum_risk":
                        result.maximum_risk,
                    "runtime_ms":
                        result.runtime_ms,
                    "expanded_nodes":
                        result.expanded_nodes,
                    "examined_edges":
                        result.relaxed_edges,
                    "validation_passed": True,
                })

        scenario["reachable_pairs"] = (
            reachable_pairs
        )

        scenario["unreachable_pairs"] = (
            unreachable_pairs
        )

        scenario_rows.append(scenario)

        print(
            f"Radius={radius:3d} m | "
            f"Affected={scenario['affected_edges']:4d} | "
            f"Infeasible={scenario['infeasible_edges']:4d} | "
            f"Reachable={reachable_pairs:2d}/30 | "
            f"Unreachable={unreachable_pairs:2d}/30"
        )

    assert nx.utils.graphs_equal(
        baseline,
        original,
    )

    scenarios = pd.DataFrame(scenario_rows)

    searches = pd.DataFrame(search_rows)

    assert len(searches) == (
        len(RADII) * NUMBER_OF_PAIRS * 3
    )

    algorithm_summary = {}

    for name, group in searches.groupby(
        "algorithm"
    ):

        algorithm_summary[name] = {
            "searches": int(len(group)),
            "found": int(group["found"].sum()),
            "not_found": int(
                (~group["found"]).sum()
            ),
            "mean_runtime_ms": float(
                group["runtime_ms"].mean()
            ),
            "mean_expanded_nodes": float(
                group["expanded_nodes"].mean()
            ),
            "mean_examined_edges": float(
                group["examined_edges"].mean()
            ),
        }

    errors = searches[
        "objective_error"
    ].dropna()

    summary = {
        "network_nodes":
            baseline.number_of_nodes(),
        "network_edges":
            baseline.number_of_edges(),
        "scenario_count":
            len(RADII),
        "pairs_per_scenario":
            NUMBER_OF_PAIRS,
        "optimization_cases":
            len(RADII) * NUMBER_OF_PAIRS,
        "measured_searches":
            len(searches),
        "maximum_objective_error":
            float(errors.max())
            if not errors.empty else None,
        "constraint_violations": 0,
        "all_reference_checks_passed": True,
        "baseline_preserved": True,
        "monotonicity_checks_passed": True,
        "mapper": mapper.summary(),
        "algorithms": algorithm_summary,
        "scenarios": scenario_rows,
        "benchmark_passed": True,
        "simulation_only": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    scenarios.to_csv(
        REPORT_DIR / "risk_benchmark_scenarios.csv",
        index=False,
    )

    searches.to_csv(
        REPORT_DIR / "risk_benchmark_searches.csv",
        index=False,
    )

    with (
        REPORT_DIR / "risk_benchmark_summary.json"
    ).open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nALGORITHM SUMMARY")

    print(json.dumps(
        algorithm_summary,
        indent=4,
    ))

    print(
        "\nMaximum objective error:",
        summary["maximum_objective_error"],
    )

    print("Constraint violations: 0")

    print(
        "Measured searches:",
        len(searches),
    )

    print("Baseline preserved: True")

    print(
        "\nRisk model benchmark: PASSED"
    )


if __name__ == "__main__":
    main()