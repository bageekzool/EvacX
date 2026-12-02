import json
import math
from pathlib import Path
from statistics import mean, median

import networkx as nx

from src.map_loader import (
    load_config,
    download_or_load_graph,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

REPORT_PATH = (
    PROJECT_ROOT
    / "reports"
    / "tables"
    / "graph_audit.json"
)


def analyze_graph(graph):
    node_count = graph.number_of_nodes()
    edge_count = graph.number_of_edges()

    if node_count == 0 or edge_count == 0:
        raise ValueError("Graph is empty.")

    lengths = []
    invalid_lengths = []

    oneway_count = 0
    self_loop_count = 0
    unknown_oneway_count = 0
    ordered_pairs = set()

    for u, v, key, data in graph.edges(
        keys=True, data=True
    ):
        ordered_pairs.add((u, v))

        if u == v:
            self_loop_count += 1

        oneway = data.get("oneway")

        if oneway is True:
            oneway_count += 1
        elif oneway is not False:
            unknown_oneway_count += 1

        try:
            length = float(data["length"])

            if not math.isfinite(length) or length <= 0:
                raise ValueError("Invalid length")

            lengths.append(length)

        except (KeyError, TypeError, ValueError):
            invalid_lengths.append({
                "u": u,
                "v": v,
                "key": key,
            })

    weak_components = list(
        nx.weakly_connected_components(graph)
    )

    strong_components = list(
        nx.strongly_connected_components(graph)
    )

    largest_weak = max(
        weak_components, key=len
    )

    largest_strong = max(
        strong_components, key=len
    )

    parallel_edges = (
        edge_count - len(ordered_pairs)
    )

    report = {
        "graph_type": type(graph).__name__,
        "directed": graph.is_directed(),
        "multigraph": graph.is_multigraph(),
        "crs": str(graph.graph.get("crs")),

        "nodes": node_count,
        "edges": edge_count,

        "weakly_connected_components": len(
            weak_components
        ),

        "strongly_connected_components": len(
            strong_components
        ),

        "largest_weak_component_nodes": len(
            largest_weak
        ),

        "largest_strong_component_nodes": len(
            largest_strong
        ),

        "largest_strong_component_percent": round(
            len(largest_strong) / node_count * 100,
            2,
        ),

        "oneway_edges": oneway_count,

        "oneway_percent": round(
            oneway_count / edge_count * 100,
            2,
        ),

        "unknown_oneway_edges": unknown_oneway_count,

        "parallel_extra_edges": parallel_edges,
        "self_loops": self_loop_count,

        "average_degree": round(
            2 * edge_count / node_count,
            4,
        ),

        "graph_density": round(
            nx.density(graph),
            6,
        ),

        "valid_length_count": len(lengths),

        "invalid_length_count": len(
            invalid_lengths
        ),

        "total_directed_edge_length_km": round(
            sum(lengths) / 1000,
            3,
        ),

        "minimum_edge_length_m": (
            round(min(lengths), 3)
            if lengths else None
        ),

        "maximum_edge_length_m": (
            round(max(lengths), 3)
            if lengths else None
        ),

        "mean_edge_length_m": (
            round(mean(lengths), 3)
            if lengths else None
        ),

        "median_edge_length_m": (
            round(median(lengths), 3)
            if lengths else None
        ),

        "invalid_length_edges": invalid_lengths,
    }

    report["integrity_passed"] = (
        graph.is_directed()
        and graph.is_multigraph()
        and len(invalid_lengths) == 0
    )

    return report


def print_report(report):
    print("\n" + "=" * 65)
    print("ROAD NETWORK QUALITY AUDIT")
    print("=" * 65)

    for key, value in report.items():
        if key != "invalid_length_edges":
            print(f"{key:40}: {value}")

    print("=" * 65)


def save_report(report):
    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with REPORT_PATH.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\nReport saved:")
    print(REPORT_PATH)


def main():
    config = load_config()

    graph, source = download_or_load_graph(
        config
    )

    print("Graph source:", source)

    report = analyze_graph(graph)

    print_report(report)
    save_report(report)

    if not report["integrity_passed"]:
        raise SystemExit(
            "Graph integrity audit: FAILED"
        )

    print("\nGraph integrity audit: PASSED")


if __name__ == "__main__":
    main()