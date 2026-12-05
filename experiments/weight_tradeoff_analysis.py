import json
import math
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-10

KEYS = ["pattern", "trial_id", "seed"]

GRID_SIZES = (11, 21, 101)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def optimal_weight_interval(current, candidates):
    """
    Calculate the continuous weight interval in which
    a candidate minimizes the weighted objective.
    """

    lower = 0.0
    upper = 1.0

    d_i = float(current["distance_value"])
    r_i = float(current["risk_value"])

    for other in candidates:

        d_j = float(other["distance_value"])
        r_j = float(other["risk_value"])

        coefficient = (d_i - d_j) - (r_i - r_j)
        bound = r_j - r_i

        if abs(coefficient) <= TOL:

            if bound < -TOL:
                return None

            continue

        limit = bound / coefficient

        if coefficient > 0:
            upper = min(upper, limit)
        else:
            lower = max(lower, limit)

        if lower > upper + TOL:
            return None

    lower = max(0.0, lower)
    upper = min(1.0, upper)

    if lower > upper + TOL:
        return None

    if lower > upper:
        midpoint = (lower + upper) / 2
        lower = upper = midpoint

    return lower, upper


def verify_interval(current, candidates, interval):

    if interval is None:
        return

    lower, upper = interval

    require(
        0 <= lower <= upper <= 1,
        "Invalid weight interval.",
    )

    for alpha in (lower, (lower + upper) / 2, upper):

        beta = 1 - alpha

        current_cost = (
            alpha * current["distance_value"]
            + beta * current["risk_value"]
        )

        reference = min(
            alpha * other["distance_value"]
            + beta * other["risk_value"]
            for other in candidates
        )

        require(
            math.isclose(
                current_cost,
                reference,
                rel_tol=1e-9,
                abs_tol=1e-8,
            ),
            "Analytical interval verification failed.",
        )


def grid_contains_interval(interval, grid_size):

    if interval is None:
        return False

    lower, upper = interval

    return any(
        lower - TOL <= i / (grid_size - 1)
        <= upper + TOL
        for i in range(grid_size)
    )


def to_bool(value):
    return str(value).strip().lower() == "true"


def analyze_problem(group):

    candidates = group.to_dict("records")

    rows = []

    for current in candidates:

        if not to_bool(current["pareto_efficient"]):
            continue

        interval = optimal_weight_interval(
            current, candidates
        )

        supported = interval is not None

        verify_interval(
            current, candidates, interval
        )

        row = {
            key: current[key]
            for key in KEYS
        }

        row.update({
            "solution_id": current["solution_id"],
            "distance_value": current["distance_value"],
            "risk_value": current["risk_value"],

            "supported_by_weighted_sum": supported,

            "minimum_optimal_weight":
                interval[0] if supported else None,

            "maximum_optimal_weight":
                interval[1] if supported else None,

            "interval_width":
                interval[1] - interval[0]
                if supported else None,
        })

        for size in GRID_SIZES:

            actual = to_bool(
                current[f"covered_grid_{size}"]
            )

            predicted = grid_contains_interval(
                interval, size
            )

            require(
                actual == predicted,
                "Analytical and experimental "
                "grid coverage mismatch.",
            )

            row[f"covered_grid_{size}"] = actual

        if row["covered_grid_101"]:

            category = "discovered"

        elif supported:

            category = "grid_resolution_limitation"

        else:

            category = "unsupported_pareto_solution"

        row["classification"] = category

        row["validation_passed"] = True

        rows.append(row)

    return rows


def summarize(group):

    total = len(group)

    supported = int(
        group["supported_by_weighted_sum"].sum()
    )

    discovered = int(
        group["covered_grid_101"].sum()
    )

    unsupported = total - supported

    resolution_limited = supported - discovered

    require(
        discovered + resolution_limited
        + unsupported == total,
        "Classification accounting mismatch.",
    )

    require(
        resolution_limited >= 0,
        "Invalid supported solution count.",
    )

    return {
        "pareto_points": total,

        "supported_points": supported,

        "unsupported_points": unsupported,

        "discovered_grid_101": discovered,

        "resolution_limited_points": resolution_limited,

        "maximum_weighted_sum_coverage_percent":
            100 * supported / total,

        "actual_grid_101_coverage_percent":
            100 * discovered / total,

        "supported_points_discovered_percent":
            100 * discovered / supported
            if supported else None,
    }


def analyze_default_weights(evaluations):

    table = evaluations[
        (evaluations["grid_size"] == 11)
        & (evaluations["distance_weight"].sub(0.4).abs() <= TOL)
    ].copy()

    require(
        len(table) == 400,
        "Unexpected default weight record count.",
    )

    rows = []

    for pattern, group in table.groupby(
        "pattern", sort=False
    ):

        rows.append({
            "pattern": pattern,

            "problems": len(group),

            "distance_weight": 0.4,
            "risk_weight": 0.6,

            "mean_distance_value":
                float(group["distance_value"].mean()),

            "mean_risk_value":
                float(group["risk_value"].mean()),

            "mean_objective_value":
                float(group["objective_value"].mean()),

            "pareto_efficient_selections":
                int(
                    group["pareto_efficient"]
                    .map(to_bool).sum()
                ),
        })

    return pd.DataFrame(rows)


def main():

    print("=" * 75)
    print("M3.3.4 - MULTI-OBJECTIVE TRADE-OFF ANALYSIS")
    print("=" * 75)

    candidates = pd.read_csv(
        REPORT_DIR / "weight_benchmark_candidates.csv"
    )

    evaluations = pd.read_csv(
        REPORT_DIR / "weight_benchmark_evaluations.csv"
    )

    benchmark = json.loads(
        (
            REPORT_DIR / "weight_benchmark_summary.json"
        ).read_text(encoding="utf-8-sig")
    )

    require(
        benchmark["benchmark_passed"] is True,
        "Source benchmark did not pass.",
    )

    require(
        benchmark["simulation_only"] is True,
        "Expected simulation-only results.",
    )

    require(
        len(candidates) == 8000,
        "Unexpected candidate count.",
    )

    require(
        len(evaluations) == 53200,
        "Unexpected evaluation count.",
    )

    require(
        not candidates.duplicated(
            KEYS + ["solution_id"]
        ).any(),
        "Duplicate candidates.",
    )

    require(
        candidates.groupby(KEYS).ngroups == 400,
        "Unexpected problem count.",
    )

    print("Source validation: PASSED")

    rows = []

    for keys, group in candidates.groupby(
        KEYS, sort=False
    ):

        require(
            len(group) == 20,
            "Invalid candidates per problem.",
        )

        rows.extend(analyze_problem(group))

    intervals = pd.DataFrame(rows)

    require(
        len(intervals) == 4576,
        "Unexpected Pareto point count.",
    )

    require(
        intervals["validation_passed"].all(),
        "Interval validation failed.",
    )

    expected_coverage = {
        11: 1389,
        21: 1780,
        101: 2525,
    }

    for size, expected in expected_coverage.items():

        require(
            intervals[f"covered_grid_{size}"].sum()
            == expected,
            "Coverage total mismatch.",
        )

    overall = summarize(intervals)

    pattern_rows = []

    for pattern, group in intervals.groupby(
        "pattern", sort=False
    ):

        row = {"pattern": pattern}
        row.update(summarize(group))
        pattern_rows.append(row)

    by_pattern = pd.DataFrame(pattern_rows)

    require(
        len(by_pattern) == 4,
        "Unexpected pattern count.",
    )

    convex = by_pattern[
        by_pattern["pattern"] == "convex_tradeoff"
    ].iloc[0]

    concave = by_pattern[
        by_pattern["pattern"] == "concave_tradeoff"
    ].iloc[0]

    require(
        convex["supported_points"] == 2000,
        "Convex support verification failed.",
    )

    require(
        concave["supported_points"] == 200,
        "Concave support verification failed.",
    )

    defaults = analyze_default_weights(evaluations)

    require(
        defaults["pareto_efficient_selections"].sum()
        == 400,
        "Default weight verification failed.",
    )

    outputs = {
        "weight_tradeoff_intervals.csv": intervals,

        "weight_tradeoff_by_pattern.csv": by_pattern,

        "weight_tradeoff_overall.csv":
            pd.DataFrame([overall]),

        "weight_tradeoff_default_weights.csv": defaults,
    }

    for filename, table in outputs.items():

        table.to_csv(
            REPORT_DIR / filename,
            index=False,
        )

        print(
            f"Saved: {filename} | rows={len(table)}"
        )

    summary = {
        "stage": "M3.3.4",

        "simulation_only": True,

        "analysis_type":
            "continuous_weight_interval_analysis",

        "source_problems": 400,

        "source_candidates": len(candidates),

        "pareto_points_analyzed": len(intervals),

        "grid_coverage_checks":
            len(intervals) * len(GRID_SIZES),

        "overall": overall,

        "pattern_results": pattern_rows,

        "default_weight_evaluations": 400,

        "numerical_tolerance": TOL,

        "validation_failures": 0,

        "network_integration_tested": False,

        "statistical_significance_tested": False,

        "analysis_passed": True,
    }

    path = REPORT_DIR / "weight_tradeoff_summary.json"

    path.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nRESULTS BY PATTERN")

    print(
        by_pattern.to_string(index=False)
    )

    print("\nDEFAULT WEIGHT RESULTS")

    print(
        defaults.to_string(index=False)
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(summary, indent=4)
    )

    print("\nWeight trade-off analysis: PASSED")


if __name__ == "__main__":
    main()