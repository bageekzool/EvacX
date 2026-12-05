import json
import math
import hashlib
from pathlib import Path

import networkx as nx

from src.graph_costs import load_enriched_graph


ROOT = Path(__file__).resolve().parents[1]

GRAPH_PATH = (
    ROOT / "data" / "processed"
    / "kirsehir_merkez_v1_baseline.graphml"
)

RAW_PATH = (
    ROOT / "data" / "raw"
    / "kirsehir_merkez_v1.graphml"
)

REPORT_DIR = ROOT / "reports" / "tables"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256_file(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def main():

    print("=" * 75)
    print("M4.1.2 - FINAL GRAPH VALIDATION")
    print("=" * 75)

    require(RAW_PATH.is_file(), "Raw graph missing.")
    require(GRAPH_PATH.is_file(), "Baseline graph missing.")

    graph = load_enriched_graph(GRAPH_PATH)

    require(
        isinstance(graph, nx.MultiDiGraph),
        "Expected MultiDiGraph.",
    )

    require(graph.is_directed(), "Expected directed graph.")
    require(graph.number_of_nodes() > 0, "Empty graph.")
    require(graph.number_of_edges() > 0, "No graph edges.")

    print("Graph loading: PASSED")

    invalid_coordinates = 0
    invalid_lengths = 0
    invalid_costs = 0
    invalid_risks = 0
    invalid_flags = 0

    latitudes = []
    longitudes = []

    for node, data in graph.nodes(data=True):

        try:
            latitude = float(data["y"])
            longitude = float(data["x"])

            valid = (
                math.isfinite(latitude)
                and math.isfinite(longitude)
                and -90 <= latitude <= 90
                and -180 <= longitude <= 180
            )

            if not valid:
                invalid_coordinates += 1
                continue

            latitudes.append(latitude)
            longitudes.append(longitude)

        except (KeyError, TypeError, ValueError):
            invalid_coordinates += 1

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):

        try:
            length = float(data["length"])

            if not math.isfinite(length) or length <= 0:
                invalid_lengths += 1

        except (KeyError, TypeError, ValueError):
            invalid_lengths += 1

        try:
            costs = [
                float(data[name])
                for name in (
                    "distance_cost",
                    "risk_cost",
                    "combined_cost",
                )
            ]

            if not all(
                math.isfinite(value) and value >= 0
                for value in costs
            ):
                invalid_costs += 1

        except (KeyError, TypeError, ValueError):
            invalid_costs += 1

        try:
            risk = float(data["risk"])

            if not math.isfinite(risk) or not 0 <= risk <= 1:
                invalid_risks += 1

        except (KeyError, TypeError, ValueError):
            invalid_risks += 1

        if (
            type(data.get("is_open")) is not bool
            or type(data.get("feasible")) is not bool
        ):
            invalid_flags += 1

    errors = {
        "invalid_coordinates": invalid_coordinates,
        "invalid_lengths": invalid_lengths,
        "invalid_costs": invalid_costs,
        "invalid_risks": invalid_risks,
        "invalid_flags": invalid_flags,
    }

    require(
        sum(errors.values()) == 0,
        f"Graph validation failed: {errors}",
    )

    weak_components = list(
        nx.weakly_connected_components(graph)
    )

    strong_components = list(
        nx.strongly_connected_components(graph)
    )

    largest_weak = max(weak_components, key=len)
    largest_strong = max(strong_components, key=len)

    node_count = graph.number_of_nodes()
    edge_count = graph.number_of_edges()

    feasible_count = sum(
        data["feasible"] is True
        for _, _, _, data in graph.edges(
            keys=True, data=True
        )
    )

    baseline_risk_zero = all(
        float(data["risk"]) == 0.0
        for _, _, _, data in graph.edges(
            keys=True, data=True
        )
    )

    summary = {
        "stage": "M4.1.2",
        "simulation_only": True,

        "graph_type": type(graph).__name__,
        "directed": graph.is_directed(),
        "multigraph": graph.is_multigraph(),
        "crs": str(graph.graph.get("crs")),

        "nodes": node_count,
        "edges": edge_count,

        "weak_components": len(weak_components),
        "strong_components": len(strong_components),

        "largest_weak_component": len(largest_weak),
        "largest_strong_component": len(largest_strong),

        "largest_strong_component_percent":
            100 * len(largest_strong) / node_count,

        "geographic_bounds": {
            "minimum_latitude": min(latitudes),
            "maximum_latitude": max(latitudes),
            "minimum_longitude": min(longitudes),
            "maximum_longitude": max(longitudes),
        },

        "feasible_edges": feasible_count,
        "baseline_risk_zero": baseline_risk_zero,

        "raw_graph_sha256": sha256_file(RAW_PATH),
        "baseline_graph_sha256": sha256_file(GRAPH_PATH),

        **errors,

        "graph_validation_passed": True,

        "functional_integration_tested": False,
        "physical_hazard_model": False,
        "real_world_safety_validated": False,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = (
        REPORT_DIR
        / "final_graph_validation_summary.json"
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
    print(json.dumps(summary, indent=4))

    print("\nSaved:", output)
    print("Final graph validation: PASSED")


if __name__ == "__main__":
    main()