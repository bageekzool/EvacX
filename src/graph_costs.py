import json
import math

from pathlib import Path
from statistics import mean

import networkx as nx
import osmnx as ox
import pandas as pd

from src.map_loader import (
    load_config,
    download_or_load_graph,
)

from src.optimization_model import (
    load_optimization_config,
    normalize_distance,
    normalize_risk,
    calculate_edge_cost,
    validate_risk,
    is_edge_feasible,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
TABLES_DIR = PROJECT_ROOT / "reports" / "tables"


def enrich_graph(
    graph,
    config,
    default_risk=0.0,
    default_is_open=True,
):

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Expected MultiDiGraph.")

    default_risk = validate_risk(default_risk)

    if not isinstance(default_is_open, bool):
        raise ValueError(
            "Default availability must be boolean."
        )

    enriched_graph = graph.copy()

    for u, v, key, data in enriched_graph.edges(
        keys=True,
        data=True,
    ):

        length = float(data["length"])

        risk = default_risk
        is_open = default_is_open

        data["risk"] = risk
        data["is_open"] = is_open

        data["distance_cost"] = normalize_distance(
            length,
            config,
        )

        data["risk_cost"] = normalize_risk(
            length,
            risk,
            config,
        )

        data["combined_cost"] = calculate_edge_cost(
            length,
            risk,
            config,
        )

        data["feasible"] = is_edge_feasible(
            risk,
            is_open,
            config,
        )

    return enriched_graph


def create_feasible_graph(graph):

    feasible_graph = graph.copy()

    blocked_edges = [
        (u, v, key)
        for u, v, key, data in feasible_graph.edges(
            keys=True,
            data=True,
        )
        if not data["feasible"]
    ]

    feasible_graph.remove_edges_from(blocked_edges)

    return feasible_graph


def create_edge_cost_table(graph):

    records = []

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        records.append({
            "u": u,
            "v": v,
            "key": key,
            "length_m": data["length"],
            "risk": data["risk"],
            "is_open": data["is_open"],
            "distance_cost": data["distance_cost"],
            "risk_cost": data["risk_cost"],
            "combined_cost": data["combined_cost"],
            "feasible": data["feasible"],
        })

    return pd.DataFrame(records)


def summarize_graph(graph, config):

    edges = [
        data
        for _, _, _, data in graph.edges(
            keys=True,
            data=True,
        )
    ]

    if not edges:
        raise ValueError("Graph has no edges.")

    costs = [
        float(data["combined_cost"])
        for data in edges
    ]

    risks = [
        float(data["risk"])
        for data in edges
    ]

    feasible_count = sum(
        data["feasible"]
        for data in edges
    )

    closed_count = sum(
        not data["is_open"]
        for data in edges
    )

    invalid_cost_count = sum(
        not math.isfinite(cost) or cost < 0
        for cost in costs
    )

    report = {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),

        "distance_weight": config.distance_weight,
        "risk_weight": config.risk_weight,

        "distance_reference_m":
            config.distance_reference_m,

        "maximum_edge_risk":
            config.maximum_edge_risk,

        "feasible_edges": feasible_count,

        "infeasible_edges":
            len(edges) - feasible_count,

        "closed_edges": closed_count,

        "minimum_risk": min(risks),
        "maximum_risk": max(risks),
        "mean_risk": mean(risks),

        "minimum_edge_cost": min(costs),
        "maximum_edge_cost": max(costs),
        "mean_edge_cost": mean(costs),

        "total_network_edge_cost": sum(costs),

        "invalid_cost_count": invalid_cost_count,
    }

    report["integrity_passed"] = (
        invalid_cost_count == 0
    )

    return report


def save_outputs(graph, table, report, map_id):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    TABLES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    graph_path = (
        PROCESSED_DIR
        / f"{map_id}_baseline.graphml"
    )

    table_path = (
        TABLES_DIR
        / "baseline_edge_costs.csv"
    )

    report_path = (
        TABLES_DIR
        / "baseline_cost_summary.json"
    )

    ox.io.save_graphml(
        graph,
        filepath=graph_path,
    )

    table.to_csv(
        table_path,
        index=False,
    )

    with report_path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\nGenerated files:")
    print(graph_path)
    print(table_path)
    print(report_path)
def parse_boolean(value):

    if isinstance(value, bool):
        return value

    normalized = str(value).strip().lower()

    if normalized == "true":
        return True

    if normalized == "false":
        return False

    raise ValueError(
        f"Invalid boolean value: {value}"
    )


def load_enriched_graph(graph_path):

    edge_dtypes = {
        "risk": float,
        "is_open": parse_boolean,
        "distance_cost": float,
        "risk_cost": float,
        "combined_cost": float,
        "feasible": parse_boolean,
    }

    graph = ox.io.load_graphml(
        filepath=graph_path,
        edge_dtypes=edge_dtypes,
    )

    return graph

def main():

    map_config = load_config()

    optimization_config = (
        load_optimization_config()
    )

    graph, source = download_or_load_graph(
        map_config
    )

    enriched_graph = enrich_graph(
        graph,
        optimization_config,
        default_risk=0.0,
        default_is_open=True,
    )

    feasible_graph = create_feasible_graph(
        enriched_graph
    )

    table = create_edge_cost_table(
        enriched_graph
    )

    report = summarize_graph(
        enriched_graph,
        optimization_config,
    )

    print("\n" + "=" * 65)
    print("ROAD NETWORK COST INTEGRATION")
    print("=" * 65)

    print("Graph source:", source)

    for key, value in report.items():

        if isinstance(value, float):
            print(f"{key:35}: {value:.6f}")
        else:
            print(f"{key:35}: {value}")

    print(
        "Routable edges:",
        feasible_graph.number_of_edges(),
    )

    print("\nFirst five edge cost records:")

    print(
        table.head().to_string(index=False)
    )

    if not report["integrity_passed"]:
        raise SystemExit(
            "Graph cost integration: FAILED"
        )

    save_outputs(
        enriched_graph,
        table,
        report,
        map_config["map_id"],
    )

    print("\nGraph cost integration: PASSED")


if __name__ == "__main__":
    main()