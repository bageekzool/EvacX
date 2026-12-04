import json
import math

from pathlib import Path

import pandas as pd

from src.decision_policy import (
    PolicyConfig,
    evaluate_improvement,
)

from src.solution_selection import (
    SelectionPolicy,
    select_solution,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLE_DIR = PROJECT_ROOT / "reports" / "tables"

ARCHIVE_DIR = (
    PROJECT_ROOT / "docs" / "m2_2_results"
)

TOLERANCE = 1e-8

EXPECTED_ALGORITHMS = {
    "Dijkstra",
    "A* Original",
    "A* Cached",
}


def resolve_input(filename):

    candidates = [
        TABLE_DIR / filename,
        ARCHIVE_DIR / filename,
    ]

    for path in candidates:

        if path.is_file():
            return path

    raise FileNotFoundError(filename)


def read_inputs():

    search_path = resolve_input(
        "temporal_optimization_searches.csv"
    )

    snapshot_path = resolve_input(
        "temporal_optimization_snapshots.csv"
    )

    summary_path = resolve_input(
        "temporal_optimization_summary.json"
    )

    searches = pd.read_csv(search_path)

    snapshots = pd.read_csv(snapshot_path)

    with summary_path.open(
        "r", encoding="utf-8-sig"
    ) as file:

        summary = json.load(file)

    return searches, snapshots, summary


def parse_boolean(value):

    normalized = str(value).strip().lower()

    if normalized == "true":
        return True

    if normalized == "false":
        return False

    raise ValueError(
        f"Invalid boolean value: {value}"
    )


def is_close(first, second):

    return math.isclose(
        float(first),
        float(second),
        rel_tol=1e-9,
        abs_tol=TOLERANCE,
    )


def validate_inputs(
    searches,
    snapshots,
    summary,
):

    required_search_columns = {
        "scenario_id",
        "step",
        "case_id",
        "algorithm",
        "found",
        "reference_cost",
        "objective_cost",
        "objective_error",
        "validation_passed",
    }

    required_snapshot_columns = {
        "scenario_id",
        "step",
        "intensity",
        "simulation_only",
    }

    missing_search_columns = (
        required_search_columns
        - set(searches.columns)
    )

    missing_snapshot_columns = (
        required_snapshot_columns
        - set(snapshots.columns)
    )

    if missing_search_columns:

        raise ValueError(
            f"Missing search columns: "
            f"{missing_search_columns}"
        )

    if missing_snapshot_columns:

        raise ValueError(
            f"Missing snapshot columns: "
            f"{missing_snapshot_columns}"
        )

    assert summary.get("simulation_only") is True

    assert summary.get("benchmark_passed") is True

    assert summary.get("baseline_preserved") is True

    assert summary.get(
        "all_reference_checks_passed"
    ) is True

    assert summary["constraint_violations"] == 0

    assert len(searches) == 630

    assert len(snapshots) == 21

    assert set(
        searches["algorithm"]
    ) == EXPECTED_ALGORITHMS

    assert not searches.duplicated(
        [
            "scenario_id",
            "step",
            "case_id",
            "algorithm",
        ]
    ).any()

    assert not snapshots.duplicated(
        ["scenario_id", "step"]
    ).any()

    assert searches[
        "validation_passed"
    ].map(parse_boolean).all()

    assert snapshots[
        "simulation_only"
    ].map(parse_boolean).all()

    assert snapshots[
        "intensity"
    ].between(0, 1).all()

    search_keys = set(
        searches[
            ["scenario_id", "step"]
        ].itertuples(
            index=False,
            name=None,
        )
    )

    snapshot_keys = set(
        snapshots[
            ["scenario_id", "step"]
        ].itertuples(
            index=False,
            name=None,
        )
    )

    assert search_keys == snapshot_keys

    print("Input structure validation: PASSED")


def validate_optimization_cases(searches):

    rows = []

    grouped = searches.groupby(
        [
            "scenario_id",
            "step",
            "case_id",
        ],
        sort=True,
    )

    for keys, group in grouped:

        scenario_id, step, case_id = keys

        assert len(group) == 3

        assert set(
            group["algorithm"]
        ) == EXPECTED_ALGORITHMS

        found_values = {
            parse_boolean(value)
            for value in group["found"]
        }

        assert len(found_values) == 1

        found = found_values.pop()

        maximum_error = None

        if found:

            references = group[
                "reference_cost"
            ].astype(float).tolist()

            costs = group[
                "objective_cost"
            ].astype(float).tolist()

            assert all(
                math.isfinite(value)
                and value >= 0
                for value in references + costs
            )

            reference = references[0]

            assert all(
                is_close(value, reference)
                for value in references
            )

            errors = [
                abs(value - reference)
                for value in costs
            ]

            assert all(
                is_close(value, reference)
                for value in costs
            )

            reported_errors = group[
                "objective_error"
            ].astype(float).tolist()

            for calculated, reported in zip(
                errors,
                reported_errors,
            ):

                assert is_close(
                    calculated,
                    reported,
                )

            maximum_error = max(errors)

        else:

            assert group[
                "objective_cost"
            ].isna().all()

            assert group[
                "reference_cost"
            ].isna().all()

        rows.append({
            "scenario_id": scenario_id,
            "step": int(step),
            "case_id": int(case_id),
            "algorithms_checked": len(group),
            "found": found,
            "maximum_objective_error":
                maximum_error,
            "agreement_passed": True,
        })

    result = pd.DataFrame(rows)

    assert len(result) == 210

    print("Optimization case agreement: PASSED")

    return result


def validate_policy_interfaces():

    thresholds = [
        0.0,
        0.01,
        0.025,
        0.05,
        0.10,
        0.15,
        0.20,
    ]

    cost_pairs = [
        (10.0, 10.0),
        (10.0, 9.9),
        (10.0, 9.7),
        (10.0, 9.5),
        (10.0, 9.0),
        (10.0, 8.0),
        (10.0, 12.0),
        (10.0, 0.0),
        (0.0, 0.0),
        (0.0, 1.0),
    ]

    rows = []

    for threshold in thresholds:

        config = PolicyConfig(
            improvement_threshold=threshold
        )

        for previous, candidate in cost_pairs:

            improvement = evaluate_improvement(
                previous,
                candidate,
                config,
            )

            for policy in SelectionPolicy:

                result = select_solution(
                    previous,
                    candidate,
                    policy,
                    config,
                )

                assert is_close(
                    result.previous_cost,
                    previous,
                )

                assert is_close(
                    result.candidate_cost,
                    candidate,
                )

                assert (
                    result.selected_cost
                    <= previous + TOLERANCE
                )

                assert result.selected in {
                    "previous",
                    "candidate",
                }

                expected_cost = (
                    candidate
                    if result.selected == "candidate"
                    else previous
                )

                assert is_close(
                    result.selected_cost,
                    expected_cost,
                )

                if (
                    policy
                    == SelectionPolicy.ALWAYS_BEST
                ):

                    assert is_close(
                        result.selected_cost,
                        min(previous, candidate),
                    )

                else:

                    assert (
                        result.changed
                        == improvement.meets_threshold
                    )

                rows.append({
                    "threshold": threshold,
                    "policy": policy.value,
                    "previous_cost": previous,
                    "candidate_cost": candidate,
                    "selected_cost":
                        result.selected_cost,
                    "changed": result.changed,
                    "reason": result.reason,
                    "validation_passed": True,
                })

    result = pd.DataFrame(rows)

    assert len(result) == 140

    print("Policy interface validation: PASSED")

    return result


def main():

    print("=" * 70)

    print("M2.4.2 - INTEGRATED RESULT VALIDATION")

    print("=" * 70)

    searches, snapshots, summary = read_inputs()

    print("Search records:", len(searches))

    print("Snapshot records:", len(snapshots))

    validate_inputs(
        searches,
        snapshots,
        summary,
    )

    cases = validate_optimization_cases(
        searches
    )

    policy_checks = validate_policy_interfaces()

    observed_errors = cases[
        "maximum_objective_error"
    ].dropna()

    maximum_error = (
        float(observed_errors.max())
        if len(observed_errors)
        else None
    )

    found_cases = int(
        cases["found"].sum()
    )

    report = {
        "stage": "M2.4.2.1",

        "simulation_only": True,

        "validation_type":
            "offline_component_result_validation",

        "search_records": len(searches),

        "snapshot_records": len(snapshots),

        "optimization_cases": len(cases),

        "reachable_cases": found_cases,

        "unreachable_cases":
            len(cases) - found_cases,

        "policy_interface_checks":
            len(policy_checks),

        "maximum_objective_error":
            maximum_error,

        "input_validation_passed": True,

        "optimization_agreement_passed": True,

        "policy_validation_passed": True,

        "live_network_integration_tested": False,

        "vehicle_movement_simulated": False,

        "validation_passed": True,
    }

    TABLE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    cases.to_csv(
        TABLE_DIR
        / "integrated_case_validation.csv",
        index=False,
    )

    policy_checks.to_csv(
        TABLE_DIR
        / "integrated_policy_validation.csv",
        index=False,
    )

    output_path = (
        TABLE_DIR
        / "integrated_validation_summary.json"
    )

    with output_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False,
        )

    print("\nFINAL SUMMARY")

    print("-" * 70)

    print(json.dumps(
        report,
        indent=4,
    ))

    print("\nSaved:", output_path)

    print("\nIntegrated result validation: PASSED")


if __name__ == "__main__":
    main()