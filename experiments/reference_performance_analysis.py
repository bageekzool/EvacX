import json
import math

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = PROJECT_ROOT / "reports" / "tables"

ALGORITHMS = [
    "Dijkstra",
    "A* Original",
    "A* Cached",
]

PATTERNS = [
    "connected",
    "disconnected",
    "parallel_edges",
    "zero_cost",
]

ABS_TOL = 1e-8


def parse_boolean(value):

    value = str(value).strip().lower()

    if value == "true":
        return True

    if value == "false":
        return False

    raise ValueError(
        f"Invalid boolean value: {value}"
    )


def read_inputs():

    searches = pd.read_csv(
        TABLE_DIR
        / "reference_validation_searches.csv"
    )

    graphs = pd.read_csv(
        TABLE_DIR
        / "reference_validation_graphs.csv"
    )

    with (
        TABLE_DIR
        / "reference_validation_summary.json"
    ).open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        summary = json.load(file)

    return searches, graphs, summary


def validate_inputs(
    searches,
    graphs,
    summary,
):

    required_search_columns = {
        "graph_id",
        "case_id",
        "pattern",
        "seed",
        "source",
        "target",
        "algorithm",
        "found",
        "reference_cost",
        "objective_cost",
        "objective_error",
        "expanded_nodes",
        "examined_edges",
        "runtime_ms",
        "validation_passed",
    }

    required_graph_columns = {
        "graph_id",
        "pattern",
        "seed",
        "nodes",
        "edges",
        "feasible_edges",
        "cache_preprocessing_ms",
    }

    assert required_search_columns.issubset(
        searches.columns
    )

    assert required_graph_columns.issubset(
        graphs.columns
    )

    assert summary["benchmark_passed"] is True

    assert summary["simulation_only"] is True

    assert summary["constraint_violations"] == 0

    assert summary["validation_failures"] == 0

    assert len(searches) == 600

    assert len(graphs) == 40

    assert searches["case_id"].nunique() == 200

    assert graphs["graph_id"].is_unique

    assert not searches.duplicated(
        ["case_id", "algorithm"]
    ).any()

    assert set(
        searches["algorithm"]
    ) == set(ALGORITHMS)

    assert set(
        searches["pattern"]
    ) == set(PATTERNS)

    assert set(
        searches["graph_id"]
    ) == set(
        graphs["graph_id"]
    )

    searches["found"] = searches[
        "found"
    ].map(parse_boolean)

    searches["validation_passed"] = searches[
        "validation_passed"
    ].map(parse_boolean)

    assert searches[
        "validation_passed"
    ].all()

    for column in [
        "runtime_ms",
        "expanded_nodes",
        "examined_edges",
    ]:

        searches[column] = pd.to_numeric(
            searches[column],
            errors="raise",
        )

        values = searches[
            column
        ].to_numpy()

        assert np.isfinite(values).all()

        assert (values >= 0).all()

    assert np.isfinite(
        graphs["cache_preprocessing_ms"]
    ).all()

    assert (
        graphs["cache_preprocessing_ms"] >= 0
    ).all()

    assert searches[
        "found"
    ].sum() == 540

    assert (
        ~searches["found"]
    ).sum() == 60

    for case_id, group in searches.groupby(
        "case_id"
    ):

        assert len(group) == 3

        assert set(
            group["algorithm"]
        ) == set(ALGORITHMS)

        for column in [
            "graph_id",
            "pattern",
            "seed",
            "source",
            "target",
            "found",
        ]:

            assert group[column].nunique() == 1

        if bool(group["found"].iloc[0]):

            costs = group[
                "objective_cost"
            ].to_numpy(dtype=float)

            references = group[
                "reference_cost"
            ].to_numpy(dtype=float)

            assert np.isfinite(costs).all()

            assert np.isfinite(references).all()

            assert (costs >= 0).all()

            assert np.allclose(
                costs,
                references,
                rtol=1e-9,
                atol=ABS_TOL,
            )

            assert np.allclose(
                references,
                references[0],
                rtol=1e-9,
                atol=ABS_TOL,
            )

        else:

            assert group[
                "objective_cost"
            ].isna().all()

            assert group[
                "reference_cost"
            ].isna().all()

    print("Source validation: PASSED")


def summarize_group(group):

    runtime = group[
        "runtime_ms"
    ].to_numpy(dtype=float)

    expanded = group[
        "expanded_nodes"
    ].to_numpy(dtype=float)

    examined = group[
        "examined_edges"
    ].to_numpy(dtype=float)

    return {
        "searches": int(len(group)),

        "reachable": int(
            group["found"].sum()
        ),

        "unreachable": int(
            (~group["found"]).sum()
        ),

        "mean_runtime_ms": float(
            runtime.mean()
        ),

        "median_runtime_ms": float(
            np.median(runtime)
        ),

        "std_runtime_ms": float(
            runtime.std(ddof=1)
            if len(runtime) > 1
            else 0.0
        ),

        "minimum_runtime_ms": float(
            runtime.min()
        ),

        "p95_runtime_ms": float(
            np.percentile(runtime, 95)
        ),

        "maximum_runtime_ms": float(
            runtime.max()
        ),

        "mean_expanded_nodes": float(
            expanded.mean()
        ),

        "mean_examined_edges": float(
            examined.mean()
        ),

        "validation_failures": int(
            (~group["validation_passed"]).sum()
        ),
    }


def create_overall_results(searches):

    rows = []

    for algorithm in ALGORITHMS:

        group = searches[
            searches["algorithm"]
            == algorithm
        ]

        row = {
            "algorithm": algorithm,
        }

        row.update(
            summarize_group(group)
        )

        rows.append(row)

    return pd.DataFrame(rows)


def create_pattern_results(searches):

    rows = []

    for pattern in PATTERNS:

        for algorithm in ALGORITHMS:

            group = searches[
                (
                    searches["pattern"]
                    == pattern
                )
                &
                (
                    searches["algorithm"]
                    == algorithm
                )
            ]

            assert len(group) == 50

            row = {
                "pattern": pattern,
                "algorithm": algorithm,
            }

            row.update(
                summarize_group(group)
            )

            rows.append(row)

    return pd.DataFrame(rows)


def create_reachability_results(searches):

    rows = []

    for found in [True, False]:

        for algorithm in ALGORITHMS:

            group = searches[
                (
                    searches["found"] == found
                )
                &
                (
                    searches["algorithm"]
                    == algorithm
                )
            ]

            row = {
                "case_type": (
                    "reachable"
                    if found
                    else "unreachable"
                ),

                "algorithm": algorithm,
            }

            row.update(
                summarize_group(group)
            )

            rows.append(row)

    return pd.DataFrame(rows)


def percentage_reduction(
    baseline,
    candidate,
):

    if baseline == 0:

        return (
            0.0
            if candidate == 0
            else None
        )

    return (
        100.0
        * (baseline - candidate)
        / baseline
    )


def compare_metric(
    first,
    second,
):

    if math.isclose(
        first,
        second,
        rel_tol=1e-9,
        abs_tol=1e-12,
    ):

        return "tie"

    return (
        "win"
        if second < first
        else "loss"
    )


def create_pairwise_results(searches):

    comparisons = [
        ("Dijkstra", "A* Original"),
        ("Dijkstra", "A* Cached"),
        ("A* Original", "A* Cached"),
    ]

    metrics = [
        "runtime_ms",
        "expanded_nodes",
        "examined_edges",
    ]

    rows = []

    for case_id, group in searches.groupby(
        "case_id",
        sort=True,
    ):

        indexed = group.set_index(
            "algorithm"
        )

        for baseline, candidate in comparisons:

            first = indexed.loc[baseline]

            second = indexed.loc[candidate]

            for metric in metrics:

                baseline_value = float(
                    first[metric]
                )

                candidate_value = float(
                    second[metric]
                )

                rows.append({
                    "case_id": int(case_id),

                    "graph_id": int(
                        first["graph_id"]
                    ),

                    "pattern": first["pattern"],

                    "found": bool(
                        first["found"]
                    ),

                    "baseline": baseline,

                    "candidate": candidate,

                    "metric": metric,

                    "baseline_value":
                        baseline_value,

                    "candidate_value":
                        candidate_value,

                    "reduction_percent":
                        percentage_reduction(
                            baseline_value,
                            candidate_value,
                        ),

                    "outcome": compare_metric(
                        baseline_value,
                        candidate_value,
                    ),
                })

    return pd.DataFrame(rows)


def summarize_pairwise(pairwise):

    rows = []

    grouped = pairwise.groupby(
        [
            "baseline",
            "candidate",
            "metric",
        ],
        sort=False,
    )

    for keys, group in grouped:

        baseline, candidate, metric = keys

        outcomes = group[
            "outcome"
        ].value_counts()

        baseline_total = float(
            group["baseline_value"].sum()
        )

        candidate_total = float(
            group["candidate_value"].sum()
        )

        rows.append({
            "baseline": baseline,

            "candidate": candidate,

            "metric": metric,

            "cases": len(group),

            "wins": int(
                outcomes.get("win", 0)
            ),

            "ties": int(
                outcomes.get("tie", 0)
            ),

            "losses": int(
                outcomes.get("loss", 0)
            ),

            "baseline_mean": float(
                group["baseline_value"].mean()
            ),

            "candidate_mean": float(
                group["candidate_value"].mean()
            ),

            "pooled_reduction_percent":
                percentage_reduction(
                    baseline_total,
                    candidate_total,
                ),
        })

    return pd.DataFrame(rows)


def analyze_cache_overhead(
    searches,
    graphs,
):

    rows = []

    for graph_id, group in searches.groupby(
        "graph_id",
        sort=True,
    ):

        graph_row = graphs[
            graphs["graph_id"] == graph_id
        ].iloc[0]

        case_count = int(
            group["case_id"].nunique()
        )

        assert case_count == 5

        original_total = float(
            group.loc[
                group["algorithm"]
                == "A* Original",

                "runtime_ms",
            ].sum()
        )

        cached_search_total = float(
            group.loc[
                group["algorithm"]
                == "A* Cached",

                "runtime_ms",
            ].sum()
        )

        dijkstra_total = float(
            group.loc[
                group["algorithm"]
                == "Dijkstra",

                "runtime_ms",
            ].sum()
        )

        preprocessing = float(
            graph_row[
                "cache_preprocessing_ms"
            ]
        )

        cached_full_total = (
            preprocessing
            + cached_search_total
        )

        saving_per_search = (
            original_total
            - cached_search_total
        ) / case_count

        break_even_queries = None

        if saving_per_search > 0:

            break_even_queries = max(
                1,
                math.ceil(
                    preprocessing
                    / saving_per_search
                ),
            )

        rows.append({
            "graph_id": int(graph_id),

            "pattern": graph_row["pattern"],

            "queries": case_count,

            "cache_preprocessing_ms":
                preprocessing,

            "dijkstra_total_ms":
                dijkstra_total,

            "original_total_ms":
                original_total,

            "cached_search_total_ms":
                cached_search_total,

            "cached_full_total_ms":
                cached_full_total,

            "search_only_reduction_percent":
                percentage_reduction(
                    original_total,
                    cached_search_total,
                ),

            "full_reduction_percent":
                percentage_reduction(
                    original_total,
                    cached_full_total,
                ),

            "estimated_break_even_queries":
                break_even_queries,

            "cached_faster_including_setup":
                cached_full_total
                < original_total,

            "cached_faster_than_dijkstra":
                cached_full_total
                < dijkstra_total,
        })

    return pd.DataFrame(rows)


def main():

    print("=" * 75)

    print(
        "M2.4.4 - REFERENCE PERFORMANCE ANALYSIS"
    )

    print("=" * 75)

    searches, graphs, previous_summary = (
        read_inputs()
    )

    validate_inputs(
        searches,
        graphs,
        previous_summary,
    )

    overall = create_overall_results(
        searches
    )

    patterns = create_pattern_results(
        searches
    )

    reachability = (
        create_reachability_results(
            searches
        )
    )

    pairwise = create_pairwise_results(
        searches
    )

    comparisons = summarize_pairwise(
        pairwise
    )

    cache = analyze_cache_overhead(
        searches,
        graphs,
    )

    assert len(overall) == 3

    assert len(patterns) == 12

    assert len(reachability) == 6

    assert len(pairwise) == 1800

    assert len(comparisons) == 9

    assert len(cache) == 40

    assert (
        comparisons["wins"]
        + comparisons["ties"]
        + comparisons["losses"]
        == comparisons["cases"]
    ).all()

    assert overall[
        "validation_failures"
    ].sum() == 0

    original_total = float(
        cache["original_total_ms"].sum()
    )

    cached_search_total = float(
        cache["cached_search_total_ms"].sum()
    )

    cached_full_total = float(
        cache["cached_full_total_ms"].sum()
    )

    cache_setup_total = float(
        cache["cache_preprocessing_ms"].sum()
    )

    dijkstra_total = float(
        cache["dijkstra_total_ms"].sum()
    )

    assert math.isclose(
        cached_full_total,

        cached_search_total
        + cache_setup_total,

        rel_tol=1e-9,
        abs_tol=1e-8,
    )

    valid_break_even = cache[
        "estimated_break_even_queries"
    ].dropna()

    summary = {
        "stage": "M2.4.4",

        "simulation_only": True,

        "analysis_type":
            "descriptive_paired_performance_analysis",

        "number_of_graphs": len(graphs),

        "number_of_cases":
            int(searches["case_id"].nunique()),

        "number_of_searches": len(searches),

        "pairwise_records": len(pairwise),

        "pairwise_summary_rows":
            len(comparisons),

        "validation_failures": 0,

        "timing_repetitions_per_case": 1,

        "cache_analysis": {
            "queries_per_graph": 5,

            "dijkstra_total_ms":
                dijkstra_total,

            "original_total_ms":
                original_total,

            "cached_search_total_ms":
                cached_search_total,

            "cache_setup_total_ms":
                cache_setup_total,

            "cached_full_total_ms":
                cached_full_total,

            "search_only_reduction_percent":
                percentage_reduction(
                    original_total,
                    cached_search_total,
                ),

            "full_reduction_percent":
                percentage_reduction(
                    original_total,
                    cached_full_total,
                ),

            "graphs_faster_including_setup":
                int(
                    cache[
                        "cached_faster_including_setup"
                    ].sum()
                ),

            "graphs_faster_than_dijkstra":
                int(
                    cache[
                        "cached_faster_than_dijkstra"
                    ].sum()
                ),

            "graphs_with_break_even_estimate":
                int(len(valid_break_even)),

            "median_estimated_break_even_queries": (
                float(
                    valid_break_even.median()
                )
                if len(valid_break_even)
                else None
            ),
        },

        "statistical_significance_tested":
            False,

        "analysis_passed": True,
    }

    outputs = {
        "reference_performance_overall.csv":
            overall,

        "reference_performance_by_pattern.csv":
            patterns,

        "reference_performance_reachability.csv":
            reachability,

        "reference_performance_pairwise.csv":
            pairwise,

        "reference_performance_comparisons.csv":
            comparisons,

        "reference_performance_cache.csv":
            cache,
    }

    for filename, dataframe in outputs.items():

        dataframe.to_csv(
            TABLE_DIR / filename,
            index=False,
        )

        print(
            f"Saved: {filename} "
            f"| rows={len(dataframe)}"
        )

    output_path = (
        TABLE_DIR
        / "reference_performance_summary.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nOVERALL PERFORMANCE")

    print(
        overall.to_string(
            index=False
        )
    )

    print("\nPAIRWISE COMPARISON")

    print(
        comparisons.to_string(
            index=False
        )
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(
            summary,
            indent=4,
        )
    )

    print(
        "\nPerformance analysis: PASSED"
    )


if __name__ == "__main__":

    main()