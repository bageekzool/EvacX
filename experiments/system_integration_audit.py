import json
import hashlib
import importlib
import subprocess
import sys
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "reports" / "tables"

MODULES = {
    "src.optimization_model": [
        "OptimizationConfig",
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
    "src.alternative_risk_model": [
        "PowerRiskParameters",
        "calculate_power_risk",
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
    "src.multi_scenario_loader": [
        "load_all_scenarios",
    ],
    "src.simulation_engine": [
        "SimulationEngine",
    ],
    "src.multi_model_evaluation": [
        "MultiModelEvaluationEngine",
    ],
    "src.route_evaluator": [
        "evaluate_route",
    ],
    "src.decision_policy": [
        "PolicyConfig",
        "evaluate_improvement",
    ],
    "src.solution_selection": [
        "SelectionPolicy",
        "select_solution",
    ],
    "src.feasibility_selection": [
        "choose_feasible_solution",
    ],
    "src.advanced_temporal_policy": [
        "evaluate_advanced_temporal_policy",
        "summarize_advanced_records",
    ],
    "src.weight_analysis": [
        "WeightCombination",
        "generate_weight_combinations",
        "calculate_weighted_objective",
    ],
    "src.multi_objective_evaluation": [
        "ObjectiveCandidate",
        "find_pareto_front",
        "evaluate_weighted_candidates",
    ],
}


SUMMARY_CHECKS = [
    (
        "docs/m3_2_results/"
        "advanced_temporal_demo_summary.json",
        "demo_passed",
    ),
    (
        "docs/m3_2_results/"
        "advanced_policy_benchmark_summary.json",
        "benchmark_passed",
    ),
    (
        "docs/m3_2_results/"
        "advanced_policy_tradeoff_summary.json",
        "analysis_passed",
    ),
    (
        "docs/m3_2_results/"
        "advanced_policy_visualization_summary.json",
        "visualization_passed",
    ),
    (
        "docs/m3_3_results/"
        "controlled_weight_summary.json",
        "experiment_passed",
    ),
    (
        "docs/m3_3_results/"
        "weight_benchmark_summary.json",
        "benchmark_passed",
    ),
    (
        "docs/m3_3_results/"
        "weight_tradeoff_summary.json",
        "analysis_passed",
    ),
    (
        "docs/m3_3_results/"
        "weight_visualization_summary.json",
        "visualization_passed",
    ),
]


ARCHIVES = {
    "m3_2": {
        "result_files": 14,
        "figures": 8,
    },
    "m3_3": {
        "result_files": 16,
        "figures": 8,
    },
}


def add_check(rows, category, name, passed, details=""):

    rows.append({
        "category": category,
        "name": name,
        "passed": bool(passed),
        "details": str(details),
    })

    status = "PASS" if passed else "FAIL"

    print(f"[{status}] {category}: {name}")


def audit_modules(rows):

    for module_name, interfaces in MODULES.items():

        try:

            module = importlib.import_module(module_name)

            add_check(
                rows,
                "module_import",
                module_name,
                True,
            )

        except Exception as error:

            add_check(
                rows,
                "module_import",
                module_name,
                False,
                error,
            )

            continue

        for name in interfaces:

            interface = getattr(module, name, None)

            add_check(
                rows,
                "interface",
                f"{module_name}.{name}",
                callable(interface),
            )


def audit_summaries(rows):

    for filename, success_key in SUMMARY_CHECKS:

        path = ROOT / filename

        try:

            data = json.loads(
                path.read_text(encoding="utf-8-sig")
            )

            passed = (
                data.get(success_key) is True
                and data.get("simulation_only") is True
            )

            add_check(
                rows,
                "experiment_summary",
                filename,
                passed,
                success_key,
            )

        except Exception as error:

            add_check(
                rows,
                "experiment_summary",
                filename,
                False,
                error,
            )


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):

            digest.update(chunk)

    return digest.hexdigest()


def audit_archives(rows):

    manifest = []

    for stage, expected in ARCHIVES.items():

        directory = ROOT / "docs" / f"{stage}_results"

        result_files = sorted(
            path
            for path in directory.glob("*")
            if path.is_file()
        )

        figure_files = sorted(
            (directory / "figures").glob("*.png")
        )

        add_check(
            rows,
            "archive_count",
            f"{stage}_results",
            len(result_files) == expected["result_files"],
            len(result_files),
        )

        add_check(
            rows,
            "archive_count",
            f"{stage}_figures",
            len(figure_files) == expected["figures"],
            len(figure_files),
        )

        for path in result_files + figure_files:

            try:

                size = path.stat().st_size
                digest = sha256_file(path)

                add_check(
                    rows,
                    "archive_file",
                    path.relative_to(ROOT),
                    size > 0,
                    f"{size} bytes",
                )

                manifest.append({
                    "stage": stage,
                    "path": str(path.relative_to(ROOT)),
                    "size_bytes": size,
                    "sha256": digest,
                })

            except Exception as error:

                add_check(
                    rows,
                    "archive_file",
                    str(path),
                    False,
                    error,
                )

    return manifest


def audit_environment(rows):

    add_check(
        rows,
        "environment",
        "Python 3.11",
        sys.version_info[:2] == (3, 11),
        sys.version,
    )

    result = subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        capture_output=True,
        text=True,
    )

    add_check(
        rows,
        "environment",
        "pip check",
        result.returncode == 0,
        result.stdout.strip() or result.stderr.strip(),
    )


def get_git_commit():

    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    return (
        result.stdout.strip()
        if result.returncode == 0
        else None
    )


def main():

    print("=" * 75)
    print("M3.4.1 - SYSTEM INTEGRATION AUDIT")
    print("=" * 75)

    rows = []

    audit_environment(rows)

    audit_modules(rows)

    audit_summaries(rows)

    manifest = audit_archives(rows)

    checks = pd.DataFrame(rows)

    failed = int((~checks["passed"]).sum())

    summary = {
        "stage": "M3.4.1",
        "simulation_only": True,

        "python_version": sys.version.split()[0],
        "git_commit": get_git_commit(),

        "modules_requested": len(MODULES),

        "interfaces_requested": sum(
            len(items)
            for items in MODULES.values()
        ),

        "modules_imported": int(
            (
                (checks["category"] == "module_import")
                & checks["passed"]
            ).sum()
        ),

        "interfaces_verified": int(
            (
                (checks["category"] == "interface")
                & checks["passed"]
            ).sum()
        ),

        "experiment_summaries_checked":
            len(SUMMARY_CHECKS),

        "archived_files_hashed":
            len(manifest),

        "total_checks": len(checks),

        "passed_checks":
            int(checks["passed"].sum()),

        "failed_checks": failed,

        "functional_integration_tested": False,

        "network_integration_tested": False,

        "vehicle_movement_simulated": False,

        "audit_passed": failed == 0,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    checks.to_csv(
        REPORT_DIR / "system_integration_checks.csv",
        index=False,
    )

    pd.DataFrame(manifest).to_csv(
        REPORT_DIR / "system_archive_manifest.csv",
        index=False,
    )

    output = (
        REPORT_DIR
        / "system_integration_audit.json"
    )

    output.write_text(
        json.dumps(
            summary,
            indent=4,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print("\nFINAL SUMMARY")

    print(
        json.dumps(summary, indent=4)
    )

    if failed:

        raise RuntimeError(
            f"System audit failed: {failed} checks."
        )

    print("\nSystem integration audit: PASSED")


if __name__ == "__main__":
    main()