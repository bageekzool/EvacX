import json
import math
import random
import statistics

from pathlib import Path
from dataclasses import replace

import networkx as nx

from app.components.map_view import load_reference_graph

from src.optimization_model import load_optimization_config

from src.risk_assignment import apply_risk_snapshot

from src.multi_scenario_loader import load_all_scenarios

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.heuristic_cache import GeographicCache
from src.route_evaluator import evaluate_route


ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT / "reports" / "tables"
    / "geographic_dynamic_benchmark.json"
)

SEED = 42
NUMBER_OF_PAIRS = 20

RISK_WEIGHTS = (0.2, 0.6, 0.8)


def generate_experimental_values(graph, intensity, hazard):

    rng = random.Random(SEED)

    values = {}

    for u, v, key in sorted(graph.edges(keys=True)):

        sample = rng.random()

        if sample > 0.15:

            value = 0.0

        else:

            normalized = rng.random()

            if hazard == "synthetic_flood":
                normalized = normalized ** 2

            value = intensity * normalized

        values[(u, v, key)] = value

    return values


def summarize_algorithm(records):

    return {
        "searches": len(records),
        "successful_searches": sum(
            r["found"] for r in records
        ),
        "mean_runtime_ms": statistics.mean(
            r["runtime_ms"] for r in records
        ),
        "median_runtime_ms": statistics.median(
            r["runtime_ms"] for r in records
        ),
        "mean_expanded_nodes": statistics.mean(
            r["expanded_nodes"] for r in records
        ),
    }


def main():

    baseline = load_reference_graph()

    base_config = load_optimization_config()

    scenarios = load_all_scenarios()

    component = max(
        nx.strongly_connected_components(baseline),
        key=len,
    )

    nodes = sorted(component)

    rng = random.Random(SEED)

    pairs = set()

    while len(pairs) < NUMBER_OF_PAIRS:
        pairs.add(tuple(rng.sample(nodes, 2)))

    pairs = sorted(pairs)

    cache = GeographicCache(baseline)

    measurements = {
        "Dijkstra": [],
        "A* Cached": [],
    }

    frame_records = []

    maximum_error = 0.0
    validated_searches = 0
    unavailable_cases = 0

    for scenario_id, scenario in scenarios.items():

        for frame in scenario.create_timeline().frames():

            values = generate_experimental_values(
                baseline,
                frame.intensity,
                scenario.hazard_type,
            )

            for risk_weight in RISK_WEIGHTS:

                config = replace(
                    base_config,
                    distance_weight=1.0 - risk_weight,
                    risk_weight=risk_weight,
                )

                graph = apply_risk_snapshot(
                    baseline,
                    config,
                    edge_risks=values,
                )

                feasible_graph = graph.copy()

                excluded = [
                    (u, v, key)
                    for u, v, key, data in graph.edges(
                        keys=True, data=True
                    )
                    if data["feasible"] is not True
                ]

                feasible_graph.remove_edges_from(excluded)

                objectives = []

                reachable = 0

                for index, (source, target) in enumerate(pairs):

                    try:

                        reference = nx.shortest_path_length(
                            feasible_graph,
                            source=source,
                            target=target,
                            weight="combined_cost",
                        )

                    except nx.NetworkXNoPath:

                        reference = None

                    if index % 2 == 0:

                        dijkstra = dijkstra_search(
                            graph, source, target
                        )

                        astar = astar_search(
                            graph, source, target,
                            geographic_cache=cache,
                        )

                    else:

                        astar = astar_search(
                            graph, source, target,
                            geographic_cache=cache,
                        )

                        dijkstra = dijkstra_search(
                            graph, source, target
                        )

                    results = {
                        "Dijkstra": dijkstra,
                        "A* Cached": astar,
                    }

                    if reference is None:

                        unavailable_cases += 1

                    else:

                        reachable += 1
                        objectives.append(reference)

                    for name, result in results.items():

                        assert result.found == (
                            reference is not None
                        )

                        if result.found:

                            evaluation = evaluate_route(
                                graph,
                                source,
                                target,
                                result.edge_path,
                            )

                            assert evaluation.valid
                            assert evaluation.feasible

                            error = abs(
                                result.total_combined_cost
                                - reference
                            )

                            maximum_error = max(
                                maximum_error,
                                error,
                            )

                            assert math.isclose(
                                result.total_combined_cost,
                                reference,
                                rel_tol=1e-9,
                                abs_tol=1e-9,
                            )

                        measurements[name].append({
                            "found": result.found,
                            "runtime_ms": result.runtime_ms,
                            "expanded_nodes": result.expanded_nodes,
                        })

                        validated_searches += 1

                frame_records.append({
                    "scenario_id": scenario_id,
                    "hazard_type": scenario.hazard_type,
                    "step": frame.step,
                    "intensity": frame.intensity,
                    "risk_weight": risk_weight,
                    "distance_weight": 1 - risk_weight,
                    "excluded_edges": len(excluded),
                    "reachable_cases": reachable,
                    "unreachable_cases": (
                        NUMBER_OF_PAIRS - reachable
                    ),
                    "mean_objective": (
                        statistics.mean(objectives)
                        if objectives else None
                    ),
                })

                print(
                    scenario_id,
                    f"T{frame.step}",
                    f"RiskWeight={risk_weight}",
                    f"Reachable={reachable}/{NUMBER_OF_PAIRS}",
                    "PASS",
                    flush=True,
                )

    assert len(frame_records) == 126
    assert validated_searches == 5040

    algorithms = {
        name: summarize_algorithm(records)
        for name, records in measurements.items()
    }

    summary = {
        "experiment": "dynamic_weighted_graph_benchmark",
        "seed": SEED,
        "nodes": baseline.number_of_nodes(),
        "edges": baseline.number_of_edges(),
        "scenarios": len(scenarios),
        "temporal_frames": 42,
        "weight_combinations": len(RISK_WEIGHTS),
        "evaluated_snapshots": len(frame_records),
        "pairs_per_snapshot": NUMBER_OF_PAIRS,
        "total_cases": len(frame_records) * NUMBER_OF_PAIRS,
        "validated_searches": validated_searches,
        "unavailable_cases": unavailable_cases,
        "maximum_objective_error": maximum_error,
        "algorithms": algorithms,
        "failed_cases": 0,
        "simulation_only": True,
        "risk_assignment": "seeded_nonspatial_experimental_values",
        "route_geometry_exported": False,
        "interactive_geographic_routing": False,
        "validation_passed": True,
        "frames": frame_records,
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
    print("DYNAMIC OPTIMIZATION BENCHMARK")
    print("=" * 60)

    print(json.dumps(
        {
            key: value
            for key, value in summary.items()
            if key != "frames"
        },
        indent=2,
    ))

    print("Output:", OUTPUT)


if __name__ == "__main__":
    main()
