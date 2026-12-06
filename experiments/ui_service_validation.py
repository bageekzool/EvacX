import json
import math
from pathlib import Path
from itertools import product

from app.services.simulation_service import run_simulation


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports" / "tables"

HAZARDS = ["Yangın", "Sel"]

SCENARIOS = [
    "Artan Risk",
    "İyileşen Risk",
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

POLICIES = [
    ("Always Best", 0.0),
    ("Threshold Based", 0.0),
    ("Threshold Based", 0.05),
    ("Threshold Based", 0.20),
]

TOL = 1e-8


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_result(result, threshold):

    require(
        result["simulation_only"] is True,
        "Invalid simulation scope.",
    )

    records = result["records"]
    snapshots = result["snapshots"]

    require(
        len(records) == 7,
        "Unexpected record count.",
    )

    require(
        len(snapshots) == 7,
        "Unexpected snapshot count.",
    )

    for step, (record, snapshot) in enumerate(
        zip(records, snapshots)
    ):

        require(
            record["step"] == step,
            "Incorrect time step.",
        )

        require(
            0 <= record["intensity"] <= 1,
            "Invalid intensity.",
        )

        require(
            math.isfinite(record["runtime_ms"])
            and record["runtime_ms"] >= 0,
            "Invalid runtime.",
        )

        path = snapshot["selected_path"]

        require(
            record["available"] == (path is not None),
            "Availability mismatch.",
        )

        if path is None:

            require(
                record["objective"] is None,
                "Unexpected objective.",
            )

            continue

        graph = snapshot["graph"]

        current = "A"
        visited = {"A"}
        costs = []
        lengths = []

        for u, v, key in path:

            require(
                u == current,
                "Disconnected path.",
            )

            require(
                v not in visited,
                "Cycle detected.",
            )

            require(
                graph.has_edge(u, v, key),
                "Unknown edge.",
            )

            data = graph[u][v][key]

            require(
                data["feasible"] is True,
                "Infeasible synthetic edge.",
            )

            costs.append(
                float(data["combined_cost"])
            )

            lengths.append(
                float(data["length"])
            )

            current = v
            visited.add(v)

        require(
            current == "E",
            "Incorrect destination.",
        )

        objective = math.fsum(costs)
        distance = math.fsum(lengths)

        require(
            math.isclose(
                objective,
                record["objective"],
                abs_tol=TOL,
            ),
            "Objective mismatch.",
        )

        require(
            math.isclose(
                distance,
                record["distance_m"],
                abs_tol=TOL,
            ),
            "Distance mismatch.",
        )

        optimum = record["optimal_objective"]
        gap = objective - optimum

        require(
            gap >= -TOL,
            "Negative objective gap.",
        )

        if optimum > 0:

            bound = threshold / (1 - threshold)

            require(
                gap / optimum <= bound + TOL,
                "Threshold bound exceeded.",
            )

        else:

            require(
                abs(gap) <= TOL,
                "Zero optimum mismatch.",
            )

    return len(records)


def main():

    print("=" * 70)
    print("M4.2 - UI SIMULATION SERVICE VALIDATION")
    print("=" * 70)

    successful = 0
    failures = []
    total_frames = 0

    combinations = list(
        product(
            HAZARDS,
            SCENARIOS,
            ALGORITHMS,
            WEIGHTS,
            POLICIES,
        )
    )

    for index, case in enumerate(
        combinations,
        start=1,
    ):

        (
            hazard,
            scenario,
            algorithm,
            weight,
            policy_config,
        ) = case

        policy, threshold = policy_config

        try:

            result = run_simulation(
                hazard=hazard,
                scenario_name=scenario,
                algorithm=algorithm,
                risk_weight=weight,
                policy_name=policy,
                threshold=threshold,
            )

            frames = validate_result(
                result,
                threshold,
            )

            successful += 1
            total_frames += frames

            print(
                f"[{index}/{len(combinations)}] "
                f"{hazard} | {scenario} | "
                f"{algorithm} | Risk={weight:.2f} | "
                f"{policy} | T={threshold:.2f} "
                f"| PASS"
            )

        except Exception as exc:

            failure = {
                "hazard": hazard,
                "scenario": scenario,
                "algorithm": algorithm,
                "risk_weight": weight,
                "policy": policy,
                "threshold": threshold,
                "error": str(exc),
            }

            failures.append(failure)

            print(
                f"[{index}/{len(combinations)}] "
                f"FAIL: {exc}"
            )

    summary = {
        "stage": "M4.2",
        "simulation_only": True,
        "graph_type": "abstract_synthetic_graph",
        "hazard_types": len(HAZARDS),
        "scenario_profiles": len(SCENARIOS),
        "algorithms": len(ALGORITHMS),
        "weight_configurations": len(WEIGHTS),
        "policy_configurations": len(POLICIES),
        "total_cases": len(combinations),
        "successful_cases": successful,
        "failed_cases": len(failures),
        "validated_frames": total_frames,
        "failures": failures,
        "browser_ui_tested": False,
        "real_road_integration_tested": False,
        "validation_passed": len(failures) == 0,
    }

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = OUTPUT / "ui_service_validation.json"

    path.write_text(
        json.dumps(
            summary,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    if failures:
        raise SystemExit(1)

    print("\nUI simulation service validation: PASSED")


if __name__ == "__main__":
    main()