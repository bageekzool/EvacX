import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]

BASELINE = {
    "scenario_id": "fire_increasing_v1",
    "source_index": 0,
    "target_index": 399,
    "radius": 600,
    "risk_weight": 0.6,
    "algorithm": "Dijkstra",
    "policy": "Threshold Based",
    "threshold": 0.05,
}

EXPERIMENTS = [
    ("baseline", {}),
    ("risk_weight_40", {"risk_weight": 0.4}),
    ("risk_weight_80", {"risk_weight": 0.8}),
    ("radius_300", {"radius": 300}),
    ("radius_900", {"radius": 900}),
    ("threshold_0", {"threshold": 0.0}),
    ("threshold_10", {"threshold": 0.10}),
]

results = []

for name, changes in EXPERIMENTS:

    params = {**BASELINE, **changes}

    url = (
        "http://127.0.0.1:8000/api/simulation/run?"
        + urlencode(params)
    )

    with urlopen(url, timeout=120) as response:
        data = json.load(response)

    assert data["abstract_network"] is True

    records = data["records"]

    assert len(records) == 7
    assert [r["step"] for r in records] == list(range(7))

    available = [
        r for r in records if r["available"]
    ]

    selected_cost = sum(
        r["objective"] for r in available
    )

    optimal_cost = sum(
        r["optimal_objective"] for r in available
    )

    relative_gap = (
        100 * (selected_cost - optimal_cost)
        / optimal_cost
        if optimal_cost > 0 else None
    )

    result = {
        "experiment": name,
        "risk_weight": params["risk_weight"],
        "radius_m": params["radius"],
        "threshold": params["threshold"],
        "available_steps": len(available),
        "total_steps": len(records),
        "switches": sum(
            bool(r["switch"]) for r in records
        ),
        "mean_distance_m": (
            mean(r["distance_m"] for r in available)
            if available else None
        ),
        "pooled_relative_gap_percent": (
            max(0.0, relative_gap)
            if relative_gap is not None else None
        ),
        "mean_runtime_ms": mean(
            r["runtime_ms"] for r in records
        ),
    }

    results.append(result)

    print(
        name,
        "| available:", len(available),
        "| switches:", result["switches"],
        "| gap:", relative_gap,
    )

report = {
    "experiment": "one_factor_at_a_time",
    "simulation_only": True,
    "abstract_network": True,
    "baseline": BASELINE,
    "total_experiments": len(results),
    "total_steps": sum(
        r["total_steps"] for r in results
    ),
    "records": results,
}

output = json.dumps(
    report,
    indent=2,
    ensure_ascii=False,
    allow_nan=False,
)

paths = [
    ROOT / "docs" / "m4_3_results"
    / "sensitivity_analysis.json",

    ROOT / "frontend" / "public"
    / "sensitivity_analysis.json",
]

for path in paths:

    path.parent.mkdir(
        parents=True, exist_ok=True
    )

    path.write_text(
        output, encoding="utf-8"
    )

    print("Saved:", path)

print("Sensitivity experiments:", len(results))
print("Total temporal steps:", report["total_steps"])
print("Sensitivity analysis: COMPLETE")
