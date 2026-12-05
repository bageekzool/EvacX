import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

TOL = 1e-8

BUDGETS = (
    0.0, 0.01, 0.05, 0.10, 0.15,
    0.20, 0.25, 0.50, 0.75,
    1.0, 1.5, 2.0,
)

PATTERNS = (
    "always_available",
    "independent_availability",
    "persistent_unavailability",
    "global_interruption",
)


def require(condition, message):

    if not condition:
        raise ValueError(message)


def read_inputs():

    trials = pd.read_csv(
        REPORT_DIR / "advanced_policy_benchmark_trials.csv"
    )

    overall = pd.read_csv(
        REPORT_DIR / "advanced_policy_benchmark_overall.csv"
    )

    patterns = pd.read_csv(
        REPORT_DIR / "advanced_policy_benchmark_by_pattern.csv"
    )

    path = REPORT_DIR / "advanced_policy_benchmark_summary.json"

    summary = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    return trials, overall, patterns, summary


def validate_inputs(trials, overall, patterns, summary):

    require(
        summary["benchmark_passed"] is True,
        "Benchmark did not pass.",
    )

    require(
        summary["simulation_only"] is True,
        "Expected simulation-only results.",
    )

    require(len(trials) == 3200, "Invalid trial count.")
    require(len(overall) == 8, "Invalid policy count.")
    require(len(patterns) == 32, "Invalid pattern count.")

    require(
        set(patterns["pattern"]) == set(PATTERNS),
        "Unexpected patterns.",
    )

    require(
        not trials.duplicated(
            ["pattern", "trial_id", "policy_id"]
        ).any(),
        "Duplicate trials.",
    )

    require(
        overall["policy_id"].is_unique,
        "Duplicate policy summaries.",
    )

    require(
        not patterns.duplicated(
            ["pattern", "policy_id"]
        ).any(),
        "Duplicate pattern summaries.",
    )

    valid = (
        trials["validation_passed"]
        .astype(str)
        .str.lower()
        .eq("true")
    )

    require(valid.all(), "Failed trial validation.")

    for table in (overall, patterns):

        require(
            (table["validation_failures"] == 0).all(),
            "Validation failures found.",
        )

        require(
            (
                table["total_switches"]
                == table["voluntary_switches"]
                + table["forced_switches"]
            ).all(),
            "Invalid switch accounting.",
        )

        require(
            (
                table["wins"]
                + table["ties"]
                + table["losses"]
                == table["trials"]
            ).all(),
            "Invalid outcome accounting.",
        )

        for column in (
            "total_switches",
            "total_optimal_cost",
            "total_objective_gap",
            "pooled_relative_gap_percent",
        ):

            values = table[column].to_numpy(dtype=float)

            require(
                np.isfinite(values).all()
                and (values >= -TOL).all(),
                f"Invalid values: {column}",
            )

    for _, row in overall.iterrows():

        subset = trials[
            trials["policy_id"] == row["policy_id"]
        ]

        require(
            len(subset) == 400,
            "Invalid trial count per policy.",
        )

        for column in (
            "total_switches",
            "voluntary_switches",
            "forced_switches",
            "total_selected_cost",
            "total_optimal_cost",
            "total_objective_gap",
        ):

            require(
                math.isclose(
                    float(subset[column].sum()),
                    float(row[column]),
                    rel_tol=1e-9,
                    abs_tol=TOL,
                ),
                f"Summary mismatch: {column}",
            )

        expected_gap = (
            100.0 * row["total_objective_gap"]
            / row["total_optimal_cost"]
        )

        require(
            math.isclose(
                expected_gap,
                row["pooled_relative_gap_percent"],
                abs_tol=TOL,
            ),
            "Relative gap mismatch.",
        )

        subset_patterns = patterns[
            patterns["policy_id"] == row["policy_id"]
        ]

        require(
            len(subset_patterns) == 4,
            "Missing pattern summary.",
        )

        require(
            int(subset_patterns["total_switches"].sum())
            == int(row["total_switches"]),
            "Pattern switch totals mismatch.",
        )

    print("Source validation: PASSED")


def unique_policy_rows(table):

    # Threshold 0% duplicates the reference policy.
    result = table[
        table["policy_id"] != "threshold_0pct"
    ].copy()

    return result.reset_index(drop=True)


def calculate_pareto(table, scope):

    table = unique_policy_rows(table)

    rows = []

    for _, current in table.iterrows():

        current_switches = int(
            current["total_switches"]
        )

        current_gap = float(
            current["pooled_relative_gap_percent"]
        )

        dominated_by = []

        for _, other in table.iterrows():

            if other["policy_id"] == current["policy_id"]:
                continue

            other_switches = int(other["total_switches"])

            other_gap = float(
                other["pooled_relative_gap_percent"]
            )

            no_worse = (
                other_switches <= current_switches
                and other_gap <= current_gap + TOL
            )

            strictly_better = (
                other_switches < current_switches
                or other_gap < current_gap - TOL
            )

            if no_worse and strictly_better:

                dominated_by.append(other["policy_id"])

        rows.append({
            "scope": scope,

            "policy_id": current["policy_id"],

            "threshold": float(current["threshold"]),

            "total_switches": current_switches,

            "switch_reduction_percent":
                float(current["switch_reduction_percent"]),

            "objective_gap_percent": current_gap,

            "pareto_efficient": not dominated_by,

            "dominated_by": ";".join(dominated_by),
        })

    return rows


def select_under_budget(table, scope, budget):

    table = unique_policy_rows(table)

    feasible = table[
        table["pooled_relative_gap_percent"]
        <= budget + TOL
    ]

    require(
        not feasible.empty,
        "No policy satisfies the cost budget.",
    )

    best = feasible.sort_values([
        "total_switches",
        "pooled_relative_gap_percent",
        "threshold",
    ]).iloc[0]

    return {
        "scope": scope,

        "budget_percent": budget,

        "selected_policy": best["policy_id"],

        "selected_threshold": float(best["threshold"]),

        "total_switches": int(best["total_switches"]),

        "switch_reduction_percent":
            float(best["switch_reduction_percent"]),

        "objective_gap_percent":
            float(best["pooled_relative_gap_percent"]),

        "budget_satisfied": True,
    }


def analyze_switch_accounting(overall):

    baseline = overall[
        overall["policy_id"] == "always_best"
    ].iloc[0]

    rows = []

    for _, row in overall.iterrows():

        voluntary_saved = int(
            baseline["voluntary_switches"]
            - row["voluntary_switches"]
        )

        forced_added = int(
            row["forced_switches"]
            - baseline["forced_switches"]
        )

        net_saved = voluntary_saved - forced_added

        require(
            net_saved
            == int(
                baseline["total_switches"]
                - row["total_switches"]
            ),
            "Switch decomposition failed.",
        )

        rows.append({
            "policy_id": row["policy_id"],

            "threshold": float(row["threshold"]),

            "voluntary_switches_saved": voluntary_saved,

            "additional_forced_switches": forced_added,

            "net_switches_saved": net_saved,

            "objective_gap_percent":
                float(row["pooled_relative_gap_percent"]),

            "objective_gap_per_saved_switch": (
                float(row["total_objective_gap"])
                / net_saved
                if net_saved > 0
                else None
            ),
        })

    return pd.DataFrame(rows)


def analyze_gap_bounds(overall):

    rows = []

    for _, row in overall.iterrows():

        threshold = float(row["threshold"])

        theoretical_bound = (
            100.0 * threshold / (1.0 - threshold)
        )

        observed = float(
            row["maximum_step_gap_percent"]
        )

        require(
            observed <= theoretical_bound + TOL,
            "Theoretical gap bound exceeded.",
        )

        rows.append({
            "policy_id": row["policy_id"],

            "threshold": threshold,

            "theoretical_bound_percent":
                theoretical_bound,

            "observed_maximum_step_gap_percent":
                observed,

            "maximum_trial_gap_percent":
                float(row["maximum_trial_gap_percent"]),

            "pooled_gap_percent":
                float(row["pooled_relative_gap_percent"]),

            "bound_satisfied": True,
        })

    return pd.DataFrame(rows)


def analyze_trial_outcomes(trials):

    rows = []

    for policy_id, group in trials.groupby(
        "policy_id",
        sort=False,
    ):

        differences = group[
            "switch_difference"
        ].to_numpy(dtype=float)

        gaps = group[
            "relative_total_gap_percent"
        ].to_numpy(dtype=float)

        require(
            np.isfinite(differences).all(),
            "Invalid switch differences.",
        )

        require(
            np.isfinite(gaps).all(),
            "Invalid trial gaps.",
        )

        rows.append({
            "policy_id": policy_id,

            "trials": len(group),

            "wins": int((differences > 0).sum()),

            "ties": int((differences == 0).sum()),

            "losses": int((differences < 0).sum()),

            "mean_switches_saved":
                float(differences.mean()),

            "median_switches_saved":
                float(np.median(differences)),

            "minimum_switches_saved":
                float(differences.min()),

            "maximum_switches_saved":
                float(differences.max()),

            "median_trial_gap_percent":
                float(np.median(gaps)),

            "p95_trial_gap_percent":
                float(np.quantile(gaps, 0.95)),
        })

    return pd.DataFrame(rows)


def main():

    print("=" * 75)
    print("M3.2.4 - ADVANCED POLICY TRADE-OFF ANALYSIS")
    print("=" * 75)

    trials, overall, patterns, summary = read_inputs()

    validate_inputs(
        trials, overall, patterns, summary
    )

    scopes = [("overall", overall)]

    for pattern in PATTERNS:

        scopes.append((
            pattern,
            patterns[patterns["pattern"] == pattern],
        ))

    pareto_rows = []
    budget_rows = []

    for scope, table in scopes:

        pareto_rows.extend(
            calculate_pareto(table, scope)
        )

        for budget in BUDGETS:

            budget_rows.append(
                select_under_budget(
                    table, scope, budget
                )
            )

    pareto = pd.DataFrame(pareto_rows)

    budgets = pd.DataFrame(budget_rows)

    accounting = analyze_switch_accounting(overall)

    bounds = analyze_gap_bounds(overall)

    outcomes = analyze_trial_outcomes(trials)

    require(len(pareto) == 35, "Invalid Pareto count.")
    require(len(budgets) == 60, "Invalid budget count.")
    require(len(accounting) == 8, "Invalid accounting count.")
    require(len(bounds) == 8, "Invalid bound count.")
    require(len(outcomes) == 8, "Invalid outcome count.")

    require(
        budgets["budget_satisfied"].all(),
        "Budget violation.",
    )

    require(
        bounds["bound_satisfied"].all(),
        "Gap bound violation.",
    )

    overall_pareto = pareto[
        (pareto["scope"] == "overall")
        & pareto["pareto_efficient"]
    ]

    selected = select_under_budget(
        overall,
        "overall",
        0.20,
    )

    selected_five = overall[
        overall["policy_id"] == "threshold_5pct"
    ].iloc[0]

    result = {
        "stage": "M3.2.4",

        "simulation_only": True,

        "analysis_type":
            "descriptive_policy_tradeoff_analysis",

        "source_trials": len(trials),

        "analysis_scopes": len(scopes),

        "pareto_records": len(pareto),

        "overall_pareto_efficient_policies":
            overall_pareto["policy_id"].tolist(),

        "budget_evaluations": len(budgets),

        "budget_levels_percent": list(BUDGETS),

        "switch_accounting_records": len(accounting),

        "gap_bound_records": len(bounds),

        "trial_outcome_records": len(outcomes),

        "illustrative_budget_selection": selected,

        "threshold_5pct": {
            "total_switches":
                int(selected_five["total_switches"]),

            "switch_reduction_percent":
                float(selected_five["switch_reduction_percent"]),

            "pooled_relative_gap_percent":
                float(selected_five["pooled_relative_gap_percent"]),

            "maximum_step_gap_percent":
                float(selected_five["maximum_step_gap_percent"]),

            "wins": int(selected_five["wins"]),

            "ties": int(selected_five["ties"]),

            "losses": int(selected_five["losses"]),
        },

        "zero_threshold_duplicate_excluded": True,

        "statistical_significance_tested": False,

        "independent_test_set_used": False,

        "network_integration_tested": False,

        "validation_failures": 0,

        "analysis_passed": True,
    }

    outputs = {
        "advanced_policy_tradeoff_pareto.csv": pareto,

        "advanced_policy_tradeoff_budgets.csv": budgets,

        "advanced_policy_tradeoff_switches.csv": accounting,

        "advanced_policy_tradeoff_bounds.csv": bounds,

        "advanced_policy_tradeoff_outcomes.csv": outcomes,
    }

    for name, table in outputs.items():

        table.to_csv(
            REPORT_DIR / name,
            index=False,
        )

        print(f"Saved: {name} | rows={len(table)}")

    output = (
        REPORT_DIR
        / "advanced_policy_tradeoff_summary.json"
    )

    output.write_text(
        json.dumps(result, indent=4, allow_nan=False),
        encoding="utf-8",
    )

    print("\nOVERALL PARETO FRONT")

    print(
        overall_pareto.to_string(index=False)
    )

    print("\nOVERALL BUDGET SELECTION")

    print(
        budgets[
            budgets["scope"] == "overall"
        ].to_string(index=False)
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(result, indent=4, allow_nan=False)
    )

    print("\nAdvanced policy trade-off analysis: PASSED")


if __name__ == "__main__":
    main()