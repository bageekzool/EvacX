import importlib
import inspect
import json
import subprocess

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


REQUIRED_FILES = [
    "configs/map_config.json",
    "configs/optimization_config.json",
    "configs/fire_scenarios.json",

    "data/raw/kirsehir_merkez_v1.graphml",
    "data/processed/kirsehir_merkez_v1_baseline.graphml",

    "src/optimization_model.py",
    "src/graph_costs.py",
    "src/graph_utils.py",
    "src/dijkstra.py",
    "src/astar.py",
    "src/heuristics.py",
    "src/heuristic_cache.py",
    "src/risk_model.py",
    "src/risk_assignment.py",
    "src/spatial_risk.py",
    "src/scenario_timeline.py",
    "src/scenario_loader.py",
    "src/simulation_engine.py",
    "src/route_result.py",
    "src/route_evaluator.py",
    "src/decision_policy.py",
    "src/solution_selection.py",
    "src/temporal_policy.py",

    "docs/m2_1_risk_model_summary.md",
    "docs/m2_2_simulation_summary.md",
    "docs/m2_3_policy_summary.md",

    "docs/m2_3_results/policy_sensitivity_summary.json",
    "docs/m2_3_results/policy_sensitivity_trials.csv",
    "docs/m2_3_results/policy_sensitivity_overall.csv",
]


REQUIRED_INTERFACES = {
    "src.optimization_model": [
        "OptimizationConfig",
        "load_optimization_config",
        "calculate_edge_cost",
        "is_edge_feasible",
    ],

    "src.graph_costs": [
        "enrich_graph",
        "create_feasible_graph",
        "load_enriched_graph",
    ],

    "src.dijkstra": [
        "dijkstra_search",
    ],

    "src.astar": [
        "astar_search",
    ],

    "src.heuristic_cache": [
        "GeographicCache",
    ],

    "src.risk_model": [
        "RiskParameters",
        "calculate_spatial_risk",
    ],

    "src.risk_assignment": [
        "apply_risk_snapshot",
        "summarize_risk_snapshot",
    ],

    "src.spatial_risk": [
        "SyntheticRiskSource",
        "SpatialRiskMapper",
    ],

    "src.scenario_loader": [
        "ScenarioDefinition",
        "load_scenarios",
    ],

    "src.simulation_engine": [
        "SimulationSnapshot",
        "SimulationEngine",
    ],

    "src.route_result": [
        "RouteResult",
    ],

    "src.route_evaluator": [
        "RouteEvaluation",
        "evaluate_route",
    ],

    "src.decision_policy": [
        "PolicyConfig",
        "evaluate_improvement",
    ],

    "src.solution_selection": [
        "SelectionPolicy",
        "SelectionResult",
        "select_solution",
    ],

    "src.temporal_policy": [
        "TemporalSelectionRecord",
        "evaluate_temporal_policy",
        "summarize_temporal_records",
    ],
}


def check_files():

    results = []

    for relative_path in REQUIRED_FILES:

        path = PROJECT_ROOT / relative_path

        exists = path.is_file()

        size = (
            path.stat().st_size
            if exists else 0
        )

        passed = exists and size > 0

        results.append({
            "path": relative_path,
            "exists": exists,
            "size_bytes": size,
            "passed": passed,
        })

        status = "PASS" if passed else "FAIL"

        print(
            f"[{status}] {relative_path}"
        )

    return results


def check_interfaces():

    results = []

    for module_name, names in REQUIRED_INTERFACES.items():

        try:

            module = importlib.import_module(
                module_name
            )

        except Exception as error:

            print(
                f"[FAIL] {module_name}: {error}"
            )

            for name in names:

                results.append({
                    "module": module_name,
                    "name": name,
                    "signature": None,
                    "passed": False,
                    "error": str(error),
                })

            continue

        for name in names:

            obj = getattr(
                module,
                name,
                None,
            )

            passed = callable(obj)

            signature = None

            if passed:

                try:

                    signature = str(
                        inspect.signature(obj)
                    )

                except (ValueError, TypeError):

                    signature = "Unavailable"

            results.append({
                "module": module_name,
                "name": name,
                "signature": signature,
                "passed": passed,
            })

            status = "PASS" if passed else "FAIL"

            print(
                f"[{status}] "
                f"{module_name}.{name}"
            )

            if signature is not None:

                print(
                    f"       {signature}"
                )

    return results


def check_previous_results():

    path = (
        PROJECT_ROOT
        / "docs"
        / "m2_3_results"
        / "policy_sensitivity_summary.json"
    )

    with path.open(
        "r",
        encoding="utf-8-sig",
    ) as file:

        summary = json.load(file)

    checks = {
        "simulation_only": (
            summary.get("simulation_only")
            is True
        ),

        "benchmark_passed": (
            summary.get("benchmark_passed")
            is True
        ),

        "previous_validation_passed": (
            summary.get(
                "all_validation_checks_passed"
            ) is True
        ),

        "problem_count_correct": (
            summary.get("number_of_problems")
            == 400
        ),

        "policy_evaluation_count_correct": (
            summary.get("policy_evaluations")
            == 3200
        ),

        "decision_record_count_correct": (
            summary.get("total_decision_records")
            == 160000
        ),

        "zero_threshold_equivalence": (
            summary.get(
                "zero_threshold_equivalence"
            ) is True
        ),

        "no_failed_validations": (
            summary.get(
                "failed_policy_validations"
            ) == 0
        ),
    }

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(
            f"[{status}] {name}"
        )

    return checks


def run_git_command(*arguments):

    result = subprocess.run(
        ["git", *arguments],

        cwd=PROJECT_ROOT,

        capture_output=True,

        text=True,

        check=True,
    )

    return result.stdout.strip()


def check_git():

    branch = run_git_command(
        "branch",
        "--show-current",
    )

    head = run_git_command(
        "rev-parse",
        "--short",
        "HEAD",
    )

    status = run_git_command(
        "status",
        "--porcelain",
    )

    print("Branch:", branch)

    print("HEAD:", head)

    print(
        "Working tree:",
        "CLEAN" if not status else "MODIFIED",
    )

    if status:

        print(status)

    return {
        "branch": branch,
        "head": head,
        "working_tree_clean": not bool(status),
        "status": status,
    }


def main():

    print("=" * 75)

    print("M2.4 - INTEGRATION READINESS CHECK")

    print("=" * 75)

    print("Project root:", PROJECT_ROOT)

    print("\n1. REQUIRED FILES")

    print("-" * 75)

    files = check_files()

    print("\n2. REQUIRED INTERFACES")

    print("-" * 75)

    interfaces = check_interfaces()

    print("\n3. PREVIOUS EXPERIMENT VALIDATION")

    print("-" * 75)

    try:

        previous_checks = (
            check_previous_results()
        )

    except Exception as error:

        previous_checks = {
            "summary_readable": False,
        }

        print(
            "[FAIL] Previous results:",
            error,
        )

    print("\n4. GIT STATUS")

    print("-" * 75)

    try:

        git = check_git()

    except Exception as error:

        git = {
            "error": str(error),
        }

        print(
            "[WARNING] Git check:",
            error,
        )

    file_failures = sum(
        not item["passed"]
        for item in files
    )

    interface_failures = sum(
        not item["passed"]
        for item in interfaces
    )

    previous_failures = sum(
        not passed
        for passed in previous_checks.values()
    )

    passed = (
        file_failures == 0
        and interface_failures == 0
        and previous_failures == 0
    )

    report = {
        "stage": "M2.4.1",

        "simulation_only": True,

        "required_files": len(files),

        "file_failures": file_failures,

        "required_interfaces": len(interfaces),

        "interface_failures": interface_failures,

        "previous_result_checks":
            len(previous_checks),

        "previous_result_failures":
            previous_failures,

        "files": files,

        "interfaces": interfaces,

        "previous_checks": previous_checks,

        "git": git,

        "readiness_passed": passed,
    }

    output_dir = (
        PROJECT_ROOT / "reports" / "tables"
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        output_dir
        / "integration_readiness.json"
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

    print("=" * 75)

    print("Required files:", len(files))

    print("File failures:", file_failures)

    print(
        "Required interfaces:",
        len(interfaces),
    )

    print(
        "Interface failures:",
        interface_failures,
    )

    print(
        "Previous result failures:",
        previous_failures,
    )

    print("Saved:", output_path)

    if not passed:

        raise SystemExit(
            "Integration readiness: FAILED"
        )

    print(
        "\nIntegration readiness: PASSED"
    )


if __name__ == "__main__":
    main()