import json
import random
import math

from pathlib import Path
from statistics import median, mean
from time import perf_counter
from unittest.mock import patch

import networkx as nx
import pandas as pd

import src.astar as astar_module

from src.dijkstra import dijkstra_search
from src.heuristics import (
    create_admissible_heuristic,
)

from experiments.baseline_benchmark import (
    load_baseline_graph,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = PROJECT_ROOT / "reports" / "tables"

SEED = 42
CASES = 30
REPETITIONS = 5


def profile_astar(graph, source, target):

    initialization_times = []

    def timed_heuristic(graph, target):

        start = perf_counter()

        result = create_admissible_heuristic(
            graph,
            target,
        )

        elapsed = (
            perf_counter() - start
        ) * 1000

        initialization_times.append(elapsed)

        return result

    with patch.object(
        astar_module,
        "create_admissible_heuristic",
        timed_heuristic,
    ):

        result = astar_module.astar_search(
            graph,
            source,
            target,
        )

    initialization_ms = sum(
        initialization_times
    )

    remaining_ms = max(
        0.0,
        result.runtime_ms - initialization_ms,
    )

    return (
        result,
        initialization_ms,
        remaining_ms,
    )


def main():

    graph = load_baseline_graph()

    largest_scc = sorted(
        max(
            nx.strongly_connected_components(
                graph
            ),
            key=len,
        )
    )

    rng = random.Random(SEED)

    pairs = []
    used = set()

    while len(pairs) < CASES:

        source, target = rng.sample(
            largest_scc, 2
        )

        pair = (source, target)

        if pair not in used:

            used.add(pair)
            pairs.append(pair)

    rows = []

    print("=" * 65)
    print("A* PERFORMANCE PROFILING")
    print("=" * 65)

    print("Cases:", CASES)
    print("Repetitions:", REPETITIONS)

    # Warm-up runs.

    source, target = pairs[0]

    profile_astar(graph, source, target)
    dijkstra_search(graph, source, target)

    for case_id, (source, target) in enumerate(
        pairs, start=1
    ):

        total_times = []
        initialization_times = []
        remaining_times = []
        dijkstra_times = []

        for repetition in range(REPETITIONS):

            if repetition % 2 == 0:

                dijkstra = dijkstra_search(
                    graph, source, target
                )

                result, init_ms, remaining_ms = (
                    profile_astar(
                        graph, source, target
                    )
                )

            else:

                result, init_ms, remaining_ms = (
                    profile_astar(
                        graph, source, target
                    )
                )

                dijkstra = dijkstra_search(
                    graph, source, target
                )

            assert result.found
            assert dijkstra.found

            assert math.isclose(
                result.total_combined_cost,
                dijkstra.total_combined_cost,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )

            total_times.append(
                result.runtime_ms
            )

            initialization_times.append(
                init_ms
            )

            remaining_times.append(
                remaining_ms
            )

            dijkstra_times.append(
                dijkstra.runtime_ms
            )

        total = median(total_times)
        initialization = median(
            initialization_times
        )

        remaining = median(
            remaining_times
        )

        rows.append({

            "case_id": case_id,

            "source": source,
            "target": target,

            "astar_total_ms": total,

            "heuristic_initialization_ms":
                initialization,

            "astar_remaining_ms": remaining,

            "dijkstra_total_ms":
                median(dijkstra_times),

            "initialization_share_percent":
                100 * initialization / total
                if total > 0 else 0.0,

            "objective_cost":
                result.total_combined_cost,

        })

        print(
            f"Case {case_id:02d}/{CASES} | "
            f"Total: {total:.4f} ms | "
            f"Init: {initialization:.4f} ms | "
            f"Remaining: {remaining:.4f} ms"
        )

    table = pd.DataFrame(rows)

    summary = {

        "cases": CASES,

        "repetitions": REPETITIONS,

        "seed": SEED,

        "mean_astar_total_ms": float(
            table["astar_total_ms"].mean()
        ),

        "mean_heuristic_initialization_ms":
            float(
                table[
                    "heuristic_initialization_ms"
                ].mean()
            ),

        "mean_astar_remaining_ms": float(
            table["astar_remaining_ms"].mean()
        ),

        "mean_dijkstra_total_ms": float(
            table["dijkstra_total_ms"].mean()
        ),

        "mean_initialization_share_percent":
            float(
                table[
                    "initialization_share_percent"
                ].mean()
            ),

        "all_objective_checks_passed": True,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    csv_path = (
        REPORT_DIR / "astar_profile_results.csv"
    )

    json_path = (
        REPORT_DIR / "astar_profile_summary.json"
    )

    table.to_csv(
        csv_path,
        index=False,
    )

    with json_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
        )

    print("\n" + "=" * 65)
    print("PROFILING SUMMARY")
    print("=" * 65)

    for key, value in summary.items():

        if isinstance(value, float):
            print(f"{key:45}: {value:.6f}")
        else:
            print(f"{key:45}: {value}")

    print("\nResults saved:")
    print(csv_path)
    print(json_path)

    print("\nA* profiling: PASSED")


if __name__ == "__main__":
    main()