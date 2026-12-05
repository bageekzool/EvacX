import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-8

SIZES = ("small", "medium", "large")

POLICIES = (
    "always_best",
    "threshold_0pct",
    "threshold_5pct",
)

KEYS = ["size", "trial_id", "seed"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(name):
    return pd.read_csv(REPORT_DIR / name)


def read_json(name):
    return json.loads(
        (REPORT_DIR / name).read_text(
            encoding="utf-8-sig"
        )
    )


def percent_change(candidate, baseline):

    if baseline == 0:
        return None

    return 100.0 * (candidate - baseline) / baseline


def validate_inputs(trials, timings, overall, summary):

    require(
        summary["benchmark_passed"] is True,
        "Source benchmark failed.",
    )

    require(
        summary["simulation_only"] is True,
        "Expected simulation-only data.",
    )

    require(
        summary["validation_failures"] == 0,
        "Source validation failure.",
    )

    require(len(trials) == 90, "Invalid trial count.")
    require(len(timings) == 450, "Invalid timing count.")
    require(len(overall) == 9, "Invalid summary count.")

    require(
        not trials.duplicated(
            KEYS + ["policy_id"]
        ).any(),
        "Duplicate trial records.",
    )

    require(
        not timings.duplicated(
            KEYS + ["policy_id", "repetition"]
        ).any(),
        "Duplicate timing records.",
    )

    require(
        set(trials["size"]) == set(SIZES),
        "Unexpected problem sizes.",
    )

    require(
        set(trials["policy_id"]) == set(POLICIES),
        "Unexpected policies.",
    )

    require(
        trials["validation_passed"]
        .astype(str)
        .str.lower()
        .eq("true")
        .all(),
        "Invalid trial validation status.",
    )

    require(
        (trials["median_runtime_ms"] > 0).all(),
        "Nonpositive runtime.",
    )

    require(
        (trials["peak_python_memory_kib"] > 0).all(),
        "Nonpositive memory measurement.",
    )

    require(
        np.isfinite(timings["runtime_ms"]).all()
        and (timings["runtime_ms"] > 0).all(),
        "Invalid timing data.",
    )

    require(
        (
            trials["total_switches"]
            == trials["voluntary_switches"]
            + trials["forced_switches"]
        ).all(),
        "Switch accounting mismatch.",
    )

    timing_groups = timings.groupby(
        KEYS + ["policy_id"]
    )

    require(
        timing_groups.ngroups == 90,
        "Invalid timing group count.",
    )

    require(
        (timing_groups.size() == 5).all(),
        "Invalid repetition count.",
    )

    medians = timing_groups[
        "runtime_ms"
    ].median().reset_index(
        name="recomputed_median"
    )

    merged = trials.merge(
        medians,
        on=KEYS + ["policy_id"],
        validate="one_to_one",
    )

    require(
        len(merged) == 90,
        "Timing alignment failed.",
    )

    require(
        np.allclose(
            merged["median_runtime_ms"],
            merged["recomputed_median"],
            atol=TOL,
            rtol=1e-9,
        ),
        "Median runtime mismatch.",
    )

    for _, row in overall.iterrows():

        group = trials[
            (trials["size"] == row["size"])
            & (
                trials["policy_id"]
                == row["policy_id"]
            )
        ]

        require(
            len(group) == 10,
            "Invalid trial group size.",
        )

        require(
            group["total_switches"].sum()
            == row["total_switches"],
            "Switch summary mismatch.",
        )

        require(
            math.isclose(
                group["median_runtime_ms"].mean(),
                row["mean_runtime_ms"],
                abs_tol=TOL,
                rel_tol=1e-9,
            ),
            "Runtime summary mismatch.",
        )

        require(
            math.isclose(
                group["total_objective_gap"].sum(),
                row["total_objective_gap"],
                abs_tol=TOL,
                rel_tol=1e-9,
            ),
            "Objective summary mismatch.",
        )

    print("Source validation: PASSED")


def analyze_paired_trials(trials):

    rows = []

    for keys, group in trials.groupby(
        KEYS, sort=False
    ):

        require(
            len(group) == 3,
            "Invalid paired trial group.",
        )

        require(
            set(group["policy_id"]) == set(POLICIES),
            "Missing paired policy.",
        )

        table = group.set_index("policy_id")

        baseline = table.loc["always_best"]

        for policy_id in POLICIES[1:]:

            candidate = table.loc[policy_id]

            require(
                baseline["available_steps"]
                == candidate["available_steps"],
                "Availability mismatch.",
            )

            require(
                math.isclose(
                    baseline["total_optimal_cost"],
                    candidate["total_optimal_cost"],
                    abs_tol=TOL,
                    rel_tol=1e-9,
                ),
                "Reference objective mismatch.",
            )

            baseline_runtime = float(
                baseline["median_runtime_ms"]
            )

            candidate_runtime = float(
                candidate["median_runtime_ms"]
            )

            runtime_difference = (
                candidate_runtime - baseline_runtime
            )

            if abs(runtime_difference) <= TOL:
                runtime_outcome = "tie"

            elif runtime_difference < 0:
                runtime_outcome = "faster"

            else:
                runtime_outcome = "slower"

            baseline_switches = int(
                baseline["total_switches"]
            )

            candidate_switches = int(
                candidate["total_switches"]
            )

            saved = baseline_switches - candidate_switches

            optimum = float(
                candidate["total_optimal_cost"]
            )

            gap = float(
                candidate["total_objective_gap"]
            )

            require(
                gap >= -TOL,
                "Negative objective gap.",
            )

            if optimum > 0:
                relative_gap = 100.0 * gap / optimum

            else:

                require(
                    abs(gap) <= TOL,
                    "Positive gap with zero optimum.",
                )

                relative_gap = 0.0

            if policy_id == "threshold_0pct":

                require(
                    saved == 0
                    and abs(gap) <= TOL,
                    "Zero-threshold equivalence failed.",
                )

            row = dict(zip(KEYS, keys))

            row.update({
                "policy_id": policy_id,

                "baseline_runtime_ms":
                    baseline_runtime,

                "candidate_runtime_ms":
                    candidate_runtime,

                "runtime_difference_ms":
                    runtime_difference,

                "runtime_change_percent":
                    percent_change(
                        candidate_runtime,
                        baseline_runtime,
                    ),

                "runtime_outcome":
                    runtime_outcome,

                "baseline_memory_kib":
                    float(
                        baseline["peak_python_memory_kib"]
                    ),

                "candidate_memory_kib":
                    float(
                        candidate["peak_python_memory_kib"]
                    ),

                "memory_change_percent":
                    percent_change(
                        candidate["peak_python_memory_kib"],
                        baseline["peak_python_memory_kib"],
                    ),

                "baseline_switches":
                    baseline_switches,

                "candidate_switches":
                    candidate_switches,

                "switches_saved":
                    saved,

                "voluntary_switches_saved":
                    int(
                        baseline["voluntary_switches"]
                        - candidate["voluntary_switches"]
                    ),

                "additional_forced_switches":
                    int(
                        candidate["forced_switches"]
                        - baseline["forced_switches"]
                    ),

                "switch_reduction_percent": (
                    100.0 * saved / baseline_switches
                    if baseline_switches > 0
                    else None
                ),

                "optimal_cost":
                    optimum,

                "objective_gap":
                    gap,

                "relative_gap_percent":
                    relative_gap,
            })

            require(
                row["voluntary_switches_saved"]
                - row["additional_forced_switches"]
                == saved,
                "Switch decomposition mismatch.",
            )

            rows.append(row)

    return pd.DataFrame(rows)


def summarize_paired(paired):

    rows = []

    for keys, group in paired.groupby(
        ["size", "policy_id"],
        sort=False,
    ):

        size, policy_id = keys

        baseline_switches = int(
            group["baseline_switches"].sum()
        )

        saved = int(group["switches_saved"].sum())

        optimum = float(
            group["optimal_cost"].sum()
        )

        gap = float(group["objective_gap"].sum())

        rows.append({
            "size": size,
            "policy_id": policy_id,

            "paired_trials": len(group),

            "faster_trials": int(
                (group["runtime_outcome"] == "faster").sum()
            ),

            "slower_trials": int(
                (group["runtime_outcome"] == "slower").sum()
            ),

            "equal_runtime_trials": int(
                (group["runtime_outcome"] == "tie").sum()
            ),

            "mean_runtime_change_percent":
                float(
                    group["runtime_change_percent"].mean()
                ),

            "median_runtime_change_percent":
                float(
                    group["runtime_change_percent"].median()
                ),

            "mean_memory_change_percent":
                float(
                    group["memory_change_percent"].mean()
                ),

            "switches_saved": saved,

            "switch_reduction_percent": (
                100.0 * saved / baseline_switches
                if baseline_switches > 0
                else None
            ),

            "fewer_switch_trials": int(
                (group["switches_saved"] > 0).sum()
            ),

            "equal_switch_trials": int(
                (group["switches_saved"] == 0).sum()
            ),

            "more_switch_trials": int(
                (group["switches_saved"] < 0).sum()
            ),

            "pooled_relative_gap_percent": (
                100.0 * gap / optimum
                if optimum > 0
                else 0.0
            ),

            "maximum_trial_gap_percent":
                float(
                    group["relative_gap_percent"].max()
                ),
        })

    return pd.DataFrame(rows)


def analyze_scalability(overall):

    rows = []

    for policy_id in POLICIES:

        table = overall[
            overall["policy_id"] == policy_id
        ].set_index("size")

        baseline = table.loc["small"]

        for size in SIZES:

            current = table.loc[size]

            steps = int(current["steps"])
            candidates = int(current["candidates"])

            workload = steps * candidates

            baseline_workload = int(
                baseline["steps"]
                * baseline["candidates"]
            )

            runtime = float(
                current["mean_runtime_ms"]
            )

            memory = float(
                current["mean_peak_python_memory_kib"]
            )

            rows.append({
                "size": size,
                "policy_id": policy_id,

                "steps": steps,
                "candidates": candidates,

                "candidate_step_pairs":
                    workload,

                "workload_growth_factor":
                    workload / baseline_workload,

                "runtime_growth_factor": (
                    runtime
                    / baseline["mean_runtime_ms"]
                ),

                "memory_growth_factor": (
                    memory
                    / baseline["mean_peak_python_memory_kib"]
                ),

                "mean_runtime_ms":
                    runtime,

                "mean_peak_python_memory_kib":
                    memory,

                "mean_runtime_per_step_ms":
                    runtime / steps,

                "runtime_per_candidate_step_us":
                    runtime * 1000 / workload,

                "mean_decisions_per_second":
                    float(
                        current["mean_decisions_per_second"]
                    ),
            })

    return pd.DataFrame(rows)


def analyze_policy_quality(trials):

    rows = []

    baseline_switches = int(
        trials[
            trials["policy_id"] == "always_best"
        ]["total_switches"].sum()
    )

    for policy_id, group in trials.groupby(
        "policy_id", sort=False
    ):

        switches = int(
            group["total_switches"].sum()
        )

        saved = baseline_switches - switches

        optimum = float(
            group["total_optimal_cost"].sum()
        )

        selected = float(
            group["total_selected_cost"].sum()
        )

        gap = float(
            group["total_objective_gap"].sum()
        )

        require(
            math.isclose(
                selected - optimum,
                gap,
                rel_tol=1e-8,
                abs_tol=TOL,
            ),
            "Quality accounting mismatch.",
        )

        rows.append({
            "policy_id": policy_id,

            "problems": len(group),

            "total_steps": int(
                group["steps"].sum()
            ),

            "available_steps": int(
                group["available_steps"].sum()
            ),

            "total_switches":
                switches,

            "switches_saved":
                saved,

            "switch_reduction_percent": (
                100.0 * saved / baseline_switches
                if baseline_switches > 0
                else None
            ),

            "total_selected_cost":
                selected,

            "total_optimal_cost":
                optimum,

            "total_objective_gap":
                gap,

            "pooled_relative_gap_percent": (
                100.0 * gap / optimum
                if optimum > 0
                else 0.0
            ),
        })

    return pd.DataFrame(rows)


def main():

    print("=" * 75)
    print("M3.4.4 - SYSTEM PERFORMANCE ANALYSIS")
    print("=" * 75)

    trials = read_csv(
        "system_performance_trials.csv"
    )

    timings = read_csv(
        "system_performance_timings.csv"
    )

    overall = read_csv(
        "system_performance_overall.csv"
    )

    source = read_json(
        "system_performance_summary.json"
    )

    validate_inputs(
        trials, timings, overall, source
    )

    paired = analyze_paired_trials(trials)

    comparisons = summarize_paired(paired)

    scalability = analyze_scalability(overall)

    quality = analyze_policy_quality(trials)

    require(len(paired) == 60, "Invalid paired count.")
    require(len(comparisons) == 6, "Invalid comparison count.")
    require(len(scalability) == 9, "Invalid scalability count.")
    require(len(quality) == 3, "Invalid quality count.")

    require(
        (
            comparisons["faster_trials"]
            + comparisons["slower_trials"]
            + comparisons["equal_runtime_trials"]
            == comparisons["paired_trials"]
        ).all(),
        "Runtime outcome count mismatch.",
    )

    require(
        (
            comparisons["fewer_switch_trials"]
            + comparisons["equal_switch_trials"]
            + comparisons["more_switch_trials"]
            == comparisons["paired_trials"]
        ).all(),
        "Switch outcome count mismatch.",
    )

    selected = quality[
        quality["policy_id"] == "threshold_5pct"
    ].iloc[0]

    outputs = {
        "system_analysis_paired.csv": paired,

        "system_analysis_comparisons.csv": comparisons,

        "system_analysis_scalability.csv": scalability,

        "system_analysis_quality.csv": quality,
    }

    for name, table in outputs.items():

        table.to_csv(
            REPORT_DIR / name,
            index=False,
        )

        print(f"Saved: {name} | rows={len(table)}")

    summary = {
        "stage": "M3.4.4",

        "simulation_only": True,

        "analysis_type":
            "descriptive_paired_performance_analysis",

        "source_policy_trials": len(trials),

        "source_timing_records": len(timings),

        "paired_comparisons": len(paired),

        "comparison_summary_rows": len(comparisons),

        "scalability_records": len(scalability),

        "quality_summary_rows": len(quality),

        "threshold_5pct": {
            "total_switches":
                int(selected["total_switches"]),

            "switches_saved":
                int(selected["switches_saved"]),

            "switch_reduction_percent":
                float(selected["switch_reduction_percent"]),

            "total_objective_gap":
                float(selected["total_objective_gap"]),

            "pooled_relative_gap_percent":
                float(selected["pooled_relative_gap_percent"]),
        },

        "memory_method": "tracemalloc",

        "statistical_significance_tested": False,

        "network_integration_tested": False,

        "vehicle_movement_simulated": False,

        "validation_failures": 0,

        "analysis_passed": True,
    }

    output = (
        REPORT_DIR
        / "system_analysis_summary.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nPAIRED PERFORMANCE COMPARISON")
    print(comparisons.to_string(index=False))

    print("\nSCALABILITY RESULTS")
    print(scalability.to_string(index=False))

    print("\nPOLICY QUALITY")
    print(quality.to_string(index=False))

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nSystem performance analysis: PASSED")


if __name__ == "__main__":
    main()