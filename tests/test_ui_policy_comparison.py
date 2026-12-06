# -*- coding: utf-8 -*-

import math

import pytest

from app.components.policy_comparison import (
    compare_policies,
    summarize_policy,
)

from app.components.metrics import (
    calculate_snapshot_metrics,
)


TOL = 1e-8

HAZARDS = [
    "Yang\u0131n",
    "Sel",
]

SCENARIOS = [
    "Artan Risk",
    "\u0130yile\u015fen Risk",
    "Dalgalanan Risk",
]

ALGORITHMS = [
    "Dijkstra",
    "A*",
]

WEIGHTS = [
    0.0,
    0.2,
    0.6,
    0.8,
    1.0,
]

THRESHOLDS = [
    0.0,
    0.05,
    0.20,
]


@pytest.mark.parametrize("hazard", HAZARDS)
@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("algorithm", ALGORITHMS)
@pytest.mark.parametrize("risk_weight", WEIGHTS)
@pytest.mark.parametrize("threshold", THRESHOLDS)
def test_policy_comparison(
    hazard,
    scenario,
    algorithm,
    risk_weight,
    threshold,
):

    comparison = compare_policies(
        hazard=hazard,
        scenario_name=scenario,
        algorithm=algorithm,
        risk_weight=risk_weight,
        threshold=threshold,
    )

    assert comparison["simulation_only"] is True

    baseline = comparison["baseline"]
    candidate = comparison["candidate"]

    first = comparison["baseline_summary"]
    second = comparison["candidate_summary"]

    assert len(baseline["records"]) == 7
    assert len(candidate["records"]) == 7

    assert first["available_steps"] == second["available_steps"]

    assert comparison["switches_saved"] == (
        first["switches"] - second["switches"]
    )

    for result in (baseline, candidate):

        summary = summarize_policy(result)

        assert summary["switches"] == (
            summary["voluntary_switches"]
            + summary["forced_switches"]
        )

        for record, snapshot in zip(
            result["records"],
            result["snapshots"],
            strict=True,
        ):

            metrics = calculate_snapshot_metrics(
                snapshot,
                record,
            )

            assert (
                metrics["feasible_edges"]
                + metrics["infeasible_edges"]
                == metrics["edges"]
            )

            if record["available"]:

                objective = (
                    (1.0 - risk_weight)
                    * metrics["distance_cost"]
                    + risk_weight
                    * metrics["risk_cost"]
                )

                assert math.isclose(
                    objective,
                    record["objective"],
                    rel_tol=1e-9,
                    abs_tol=TOL,
                )

    for a, b in zip(
        baseline["records"],
        candidate["records"],
        strict=True,
    ):

        assert a["step"] == b["step"]
        assert a["intensity"] == b["intensity"]
        assert a["available"] == b["available"]

        if not a["available"]:
            continue

        optimum = a["optimal_objective"]

        assert math.isclose(
            a["objective"],
            optimum,
            rel_tol=1e-9,
            abs_tol=TOL,
        )

        gap = b["objective"] - optimum

        assert gap >= -TOL

        if optimum > 0:

            bound = threshold / (1.0 - threshold)

            assert (
                gap / optimum
                <= bound + TOL
            )

        else:

            assert abs(gap) <= TOL

    if comparison["objective_gap"] is not None:

        assert comparison["objective_gap"] >= -TOL

    if threshold == 0.0:

        assert first["switches"] == second["switches"]

        for a, b in zip(
            baseline["snapshots"],
            candidate["snapshots"],
            strict=True,
        ):

            assert (
                a["selected_path"]
                == b["selected_path"]
            )


def test_known_fluctuating_fire_case():

    comparison = compare_policies(
        hazard="Yang\u0131n",
        scenario_name="Dalgalanan Risk",
        algorithm="Dijkstra",
        risk_weight=0.6,
        threshold=0.05,
    )

    first = comparison["baseline_summary"]
    second = comparison["candidate_summary"]

    assert first["available_steps"] == 7
    assert second["available_steps"] == 7

    assert first["switches"] == 1
    assert second["switches"] == 0

    assert math.isclose(
        comparison["switch_reduction_percent"],
        100.0,
        abs_tol=TOL,
    )

    assert math.isclose(
        comparison["objective_gap"],
        0.055,
        abs_tol=TOL,
    )

    last = comparison["candidate"]["records"][-1]

    assert last["event"] == "retained"
    assert last["switch"] is False
