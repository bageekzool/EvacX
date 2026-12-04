import json
import math
import random
import time

from pathlib import Path

import networkx as nx
import pandas as pd

from src.optimization_model import OptimizationConfig
from src.graph_costs import enrich_graph
from src.risk_assignment import apply_risk_snapshot

from src.dijkstra import dijkstra_search
from src.astar import astar_search
from src.heuristic_cache import GeographicCache
from src.route_evaluator import evaluate_route


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

SEED = 42

NUMBER_OF_NODES = 30
GRAPHS_PER_PATTERN = 10
PAIRS_PER_GRAPH = 5

PATTERNS = [
    "connected",
    "disconnected",
    "parallel_edges",
    "zero_cost",
]

ALGORITHMS = [
    "Dijkstra",
    "A* Original",
    "A* Cached",
]

ABS_TOL = 1e-8
REL_TOL = 1e-9


def close(first, second):

    return math.isclose(
        float(first),
        float(second),
        rel_tol=REL_TOL,
        abs_tol=ABS_TOL,
    )


def create_graph(pattern, seed):

    if pattern not in PATTERNS:
        raise ValueError("Unknown graph pattern.")

    rng = random.Random(seed)

    graph = nx.MultiDiGraph(
        crs="epsg:4326"
    )

    for node in range(NUMBER_OF_NODES):

        graph.add_node(
            node,
            x=(node % 6) * 0.001,
            y=(node // 6) * 0.001,
        )

    if pattern == "disconnected":

        groups = [
            list(range(15)),
            list(range(15, 30)),
        ]

    else:

        groups = [
            list(range(NUMBER_OF_NODES))
        ]

    for group in groups:

        # A bidirectional cycle guarantees
        # connectivity within each group.

        for index, source in enumerate(group):

            target = group[
                (index + 1) % len(group)
            ]

            graph.add_edge(
                source,
                target,
                length=rng.uniform(100, 500),
            )

            graph.add_edge(
                target,
                source,
                length=rng.uniform(100, 500),
            )

        # Additional directed edges.

        for _ in range(len(group) * 2):

            source, target = rng.sample(
                group,
                2,
            )

            graph.add_edge(
                source,
                target,
                length=rng.uniform(100, 700),
            )

            if pattern == "parallel_edges":

                graph.add_edge(
                    source,
                    target,
                    length=rng.uniform(50, 900),
                )

    if pattern == "zero_cost":

        config = OptimizationConfig(
            distance_weight=0.0,
            risk_weight=1.0,
        )

    else:

        config = OptimizationConfig()

    baseline = enrich_graph(
        graph,
        config,
    )

    edge_risks = {}

    for u, v, key in baseline.edges(
        keys=True
    ):

        if pattern == "zero_cost":

            value = 0.0

        else:

            value = rng.uniform(0.0, 0.7)

        edge_risks[(u, v, key)] = value

    enriched = apply_risk_snapshot(
        baseline,
        config,
        edge_risks=edge_risks,
    )

    return enriched, config


def generate_pairs(pattern, seed):

    rng = random.Random(seed + 10000)

    pairs = []

    if pattern == "disconnected":

        # Guaranteed cross-component cases.

        pairs.extend([
            (rng.randrange(15),
             rng.randrange(15, 30)),

            (rng.randrange(15, 30),
             rng.randrange(15)),
        ])

        # Guaranteed within-component cases.

        for group in [
            list(range(15)),
            list(range(15, 30)),
        ]:

            pair = tuple(
                rng.sample(group, 2)
            )

            pairs.append(pair)

        while len(pairs) < PAIRS_PER_GRAPH:

            pair = tuple(
                rng.sample(range(15), 2)
            )

            if pair not in pairs:
                pairs.append(pair)

    else:

        while len(pairs) < PAIRS_PER_GRAPH:

            pair = tuple(
                rng.sample(
                    range(NUMBER_OF_NODES),
                    2,
                )
            )

            if pair not in pairs:
                pairs.append(pair)

    assert len(pairs) == PAIRS_PER_GRAPH

    assert len(set(pairs)) == len(pairs)

    return pairs


def build_independent_reference(
    graph,
    config,
):

    reference = nx.DiGraph()

    reference.add_nodes_from(
        graph.nodes
    )

    feasible_edges = 0

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        length = float(data["length"])

        risk = float(data["risk"])

        assert math.isfinite(length)
        assert length > 0

        assert math.isfinite(risk)
        assert 0 <= risk <= 1

        assert type(data["is_open"]) is bool

        normalized_distance = (
            length / config.distance_reference_m
        )

        expected_cost = (
            config.distance_weight
            * normalized_distance
            +
            config.risk_weight
            * risk
            * normalized_distance
        )

        expected_feasible = (
            data["is_open"]
            and risk <= config.maximum_edge_risk
        )

        assert close(
            data["combined_cost"],
            expected_cost,
        )

        assert (
            data["feasible"]
            == expected_feasible
        )

        if not expected_feasible:
            continue

        feasible_edges += 1

        # Keep the minimum-cost parallel edge.

        if reference.has_edge(u, v):

            old_cost = reference[u][v]["weight"]

            if expected_cost < old_cost:

                reference[u][v]["weight"] = (
                    expected_cost
                )

        else:

            reference.add_edge(
                u,
                v,
                weight=expected_cost,
            )

    return reference, feasible_edges


def get_reference_cost(
    reference,
    source,
    target,
):

    try:

        return float(
            nx.dijkstra_path_length(
                reference,
                source,
                target,
                weight="weight",
            )
        )

    except nx.NetworkXNoPath:

        return None


def execute_algorithm(
    algorithm,
    graph,
    source,
    target,
    cache,
):

    start = time.perf_counter()

    if algorithm == "Dijkstra":

        result = dijkstra_search(
            graph,
            source,
            target,
        )

    elif algorithm == "A* Original":

        result = astar_search(
            graph,
            source,
            target,
        )

    elif algorithm == "A* Cached":

        result = astar_search(
            graph,
            source,
            target,
            geographic_cache=cache,
        )

    else:

        raise ValueError(
            f"Unknown algorithm: {algorithm}"
        )

    elapsed_ms = (
        time.perf_counter() - start
    ) * 1000

    return result, elapsed_ms


def validate_solution(
    graph,
    config,
    source,
    target,
    result,
    reference_cost,
):

    expected_found = (
        reference_cost is not None
    )

    assert result.found == expected_found

    if not expected_found:

        assert result.edge_path == []
        assert result.node_path == []

        assert result.total_combined_cost is None

        return None

    evaluation = evaluate_route(
        graph,
        source,
        target,
        result.edge_path,
    )

    assert evaluation.valid
    assert evaluation.feasible

    assert result.node_path[0] == source
    assert result.node_path[-1] == target

    assert len(result.node_path) == (
        len(result.edge_path) + 1
    )

    assert len(set(result.node_path)) == (
        len(result.node_path)
    )

    independent_costs = []
    independent_distances = []

    for index, edge in enumerate(
        result.edge_path
    ):

        u, v, key = edge

        assert graph.has_edge(u, v, key)

        assert u == result.node_path[index]

        assert v == result.node_path[index + 1]

        data = graph.edges[u, v, key]

        length = float(data["length"])
        risk = float(data["risk"])

        assert data["is_open"] is True

        assert risk <= config.maximum_edge_risk

        normalized_distance = (
            length / config.distance_reference_m
        )

        cost = (
            config.distance_weight
            * normalized_distance
            +
            config.risk_weight
            * risk
            * normalized_distance
        )

        independent_costs.append(cost)
        independent_distances.append(length)

    calculated_cost = math.fsum(
        independent_costs
    )

    calculated_distance = math.fsum(
        independent_distances
    )

    assert close(
        calculated_cost,
        reference_cost,
    )

    assert close(
        result.total_combined_cost,
        reference_cost,
    )

    assert close(
        evaluation.total_combined_cost,
        reference_cost,
    )

    assert close(
        result.total_distance_m,
        calculated_distance,
    )

    return abs(
        calculated_cost - reference_cost
    )


def summarize_algorithm(
    results,
    algorithm,
):

    group = results[
        results["algorithm"] == algorithm
    ]

    return {
        "algorithm": algorithm,

        "searches": int(len(group)),

        "reachable": int(
            group["found"].sum()
        ),

        "unreachable": int(
            (~group["found"]).sum()
        ),

        "mean_runtime_ms": float(
            group["runtime_ms"].mean()
        ),

        "median_runtime_ms": float(
            group["runtime_ms"].median()
        ),

        "mean_expanded_nodes": float(
            group["expanded_nodes"].mean()
        ),

        "mean_examined_edges": float(
            group["examined_edges"].mean()
        ),

        "validation_failures": int(
            (~group["validation_passed"]).sum()
        ),
    }


def main():

    total_start = time.perf_counter()

    print("=" * 75)

    print(
        "M2.4.3 - SYNTHETIC REFERENCE VALIDATION"
    )

    print("=" * 75)

    rows = []
    graph_rows = []

    rng = random.Random(SEED)

    seeds = rng.sample(
        range(1, 2_000_000_000),
        len(PATTERNS) * GRAPHS_PER_PATTERN,
    )

    graph_id = 0
    case_id = 0

    for pattern in PATTERNS:

        print(f"\nPattern: {pattern}")

        for trial in range(
            GRAPHS_PER_PATTERN
        ):

            seed = seeds[graph_id]

            graph_id += 1

            graph, config = create_graph(
                pattern,
                seed,
            )

            original_attributes = {
                (u, v, key): data.copy()

                for u, v, key, data

                in graph.edges(
                    keys=True,
                    data=True,
                )
            }

            reference, feasible_edges = (
                build_independent_reference(
                    graph,
                    config,
                )
            )

            cache_start = time.perf_counter()

            cache = GeographicCache(graph)

            cache_ms = (
                time.perf_counter()
                - cache_start
            ) * 1000

            pairs = generate_pairs(
                pattern,
                seed,
            )

            graph_rows.append({
                "graph_id": graph_id,

                "pattern": pattern,

                "seed": seed,

                "nodes": (
                    graph.number_of_nodes()
                ),

                "edges": (
                    graph.number_of_edges()
                ),

                "feasible_edges":
                    feasible_edges,

                "weak_components": (
                    nx.number_weakly_connected_components(
                        graph
                    )
                ),

                "cache_preprocessing_ms":
                    cache_ms,
            })

            for source, target in pairs:

                case_id += 1

                expected_cost = (
                    get_reference_cost(
                        reference,
                        source,
                        target,
                    )
                )

                # Rotate execution order.

                offset = (
                    (case_id - 1)
                    % len(ALGORITHMS)
                )

                execution_order = (
                    ALGORITHMS[offset:]
                    + ALGORITHMS[:offset]
                )

                for algorithm in execution_order:

                    result, runtime_ms = (
                        execute_algorithm(
                            algorithm,
                            graph,
                            source,
                            target,
                            cache,
                        )
                    )

                    error = validate_solution(
                        graph,
                        config,
                        source,
                        target,
                        result,
                        expected_cost,
                    )

                    rows.append({
                        "graph_id": graph_id,

                        "case_id": case_id,

                        "pattern": pattern,

                        "seed": seed,

                        "source": source,

                        "target": target,

                        "algorithm": algorithm,

                        "found": result.found,

                        "reference_cost":
                            expected_cost,

                        "objective_cost":
                            result.total_combined_cost,

                        "objective_error":
                            error,

                        "expanded_nodes":
                            result.expanded_nodes,

                        "examined_edges":
                            result.relaxed_edges,

                        "runtime_ms":
                            runtime_ms,

                        "validation_passed":
                            True,
                    })

            assert set(
                graph.edges(keys=True)
            ) == set(original_attributes)

            for edge, original in (
                original_attributes.items()
            ):

                assert graph.edges[edge] == (
                    original
                )

            print(
                f"  Graph {trial + 1:02d}/"
                f"{GRAPHS_PER_PATTERN} "
                f"| nodes={graph.number_of_nodes()} "
                f"| edges={graph.number_of_edges()} "
                f"| PASS"
            )

    results = pd.DataFrame(rows)

    graphs = pd.DataFrame(graph_rows)

    assert len(graphs) == 40

    assert results["case_id"].nunique() == 200

    assert len(results) == 600

    assert not results.duplicated(
        ["case_id", "algorithm"]
    ).any()

    assert results[
        "validation_passed"
    ].all()

    cases = results[
        results["algorithm"] == "Dijkstra"
    ]

    reachable_cases = int(
        cases["found"].sum()
    )

    unreachable_cases = (
        len(cases) - reachable_cases
    )

    assert reachable_cases == 180

    assert unreachable_cases == 20

    maximum_error = float(
        results["objective_error"]
        .dropna()
        .max()
    )

    assert maximum_error <= ABS_TOL

    algorithm_summary = [
        summarize_algorithm(
            results,
            algorithm,
        )
        for algorithm in ALGORITHMS
    ]

    pattern_summary = []

    for pattern in PATTERNS:

        subset = cases[
            cases["pattern"] == pattern
        ]

        reachable = int(
            subset["found"].sum()
        )

        pattern_summary.append({
            "pattern": pattern,

            "cases": int(len(subset)),

            "reachable": reachable,

            "unreachable":
                len(subset) - reachable,

            "validation_passed": True,
        })

    summary = {
        "stage": "M2.4.3",

        "simulation_only": True,

        "experiment_type":
            "abstract_graph_reference_validation",

        "seed": SEED,

        "number_of_graphs": len(graphs),

        "number_of_cases": len(cases),

        "number_of_searches": len(results),

        "reachable_cases":
            reachable_cases,

        "unreachable_cases":
            unreachable_cases,

        "maximum_objective_error":
            maximum_error,

        "constraint_violations": 0,

        "validation_failures": 0,

        "graph_attributes_preserved": True,

        "mean_cache_preprocessing_ms":
            float(
                graphs[
                    "cache_preprocessing_ms"
                ].mean()
            ),

        "algorithm_summary":
            algorithm_summary,

        "pattern_summary":
            pattern_summary,

        "elapsed_seconds":
            time.perf_counter() - total_start,

        "benchmark_passed": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    results.to_csv(
        REPORT_DIR
        / "reference_validation_searches.csv",
        index=False,
    )

    graphs.to_csv(
        REPORT_DIR
        / "reference_validation_graphs.csv",
        index=False,
    )

    pd.DataFrame(
        algorithm_summary
    ).to_csv(
        REPORT_DIR
        / "reference_validation_algorithms.csv",
        index=False,
    )

    pd.DataFrame(
        pattern_summary
    ).to_csv(
        REPORT_DIR
        / "reference_validation_patterns.csv",
        index=False,
    )

    with (
        REPORT_DIR
        / "reference_validation_summary.json"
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

    print("\nFINAL SUMMARY")

    print("=" * 75)

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print(
        "\nReference validation: PASSED"
    )


if __name__ == "__main__":

    main()