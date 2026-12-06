import hashlib
import json
import math

from datetime import datetime, timezone
from pathlib import Path

import networkx as nx
import osmnx as ox

from src.optimization_model import load_optimization_config
from src.graph_costs import enrich_graph, load_enriched_graph


ROOT = Path(__file__).resolve().parents[1]

CONFIG_PATH = ROOT / "configs" / "map_config_v2.json"

REPORT_DIR = ROOT / "reports" / "tables"

OLD_RAW = ROOT / "data" / "raw" / "kirsehir_merkez_v1.graphml"

OLD_BASELINE = (
    ROOT
    / "data"
    / "processed"
    / "kirsehir_merkez_v1_baseline.graphml"
)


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


def write_json(path, data):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )


def load_config():

    config = json.loads(
        CONFIG_PATH.read_text(
            encoding="utf-8-sig"
        )
    )

    require(
        config["map_id"] == "kirsehir_city_v2",
        "Unexpected map ID.",
    )

    require(
        config["distance_m"] == 5000,
        "Unexpected download distance.",
    )

    require(
        config["network_type"] == "drive",
        "Unexpected network type.",
    )

    return config


def download_or_load(config):

    path = ROOT / config["graphml_path"]

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if path.is_file():

        print("Loading saved V2 network...")

        graph = ox.load_graphml(path)

        return graph, "LOCAL_FILE"

    print("Downloading expanded OSM road network...")
    print("Distance parameter:", config["distance_m"])
    print("Network type:", config["network_type"])

    ox.settings.use_cache = True
    ox.settings.log_console = True
    ox.settings.requests_timeout = 180

    graph = ox.graph_from_point(
        center_point=(
            config["center_latitude"],
            config["center_longitude"],
        ),

        dist=config["distance_m"],
        dist_type=config["dist_type"],
        network_type=config["network_type"],
        simplify=config["simplify"],
        retain_all=config["retain_all"],
        truncate_by_edge=False,
    )

    validate_graph(graph)

    ox.save_graphml(
        graph,
        filepath=path,
    )

    return graph, "OSM_DOWNLOAD"


def validate_graph(graph):

    require(
        isinstance(graph, nx.MultiDiGraph),
        "Expected MultiDiGraph.",
    )

    require(
        graph.is_directed(),
        "Expected directed network.",
    )

    require(
        str(graph.graph.get("crs")).lower()
        == "epsg:4326",
        "Unexpected coordinate system.",
    )

    require(
        graph.number_of_nodes() > 0,
        "Empty network.",
    )

    require(
        graph.number_of_edges() > 0,
        "No network edges.",
    )

    for node, data in graph.nodes(data=True):

        latitude = float(data["y"])
        longitude = float(data["x"])

        require(
            math.isfinite(latitude)
            and math.isfinite(longitude)
            and -90 <= latitude <= 90
            and -180 <= longitude <= 180,
            f"Invalid coordinates: {node}",
        )

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        length = float(data["length"])

        require(
            math.isfinite(length)
            and length > 0,
            f"Invalid edge length: {(u, v, key)}",
        )


def summarize_graph(graph):

    validate_graph(graph)

    weak = list(
        nx.weakly_connected_components(graph)
    )

    strong = list(
        nx.strongly_connected_components(graph)
    )

    largest_weak = max(
        len(component)
        for component in weak
    )

    largest_strong = max(
        len(component)
        for component in strong
    )

    nodes = graph.number_of_nodes()
    edges = graph.number_of_edges()

    lengths = [
        float(data["length"])
        for _, _, _, data in graph.edges(
            keys=True,
            data=True,
        )
    ]

    latitudes = [
        float(data["y"])
        for _, data in graph.nodes(data=True)
    ]

    longitudes = [
        float(data["x"])
        for _, data in graph.nodes(data=True)
    ]

    return {
        "graph_type": type(graph).__name__,

        "nodes": nodes,
        "edges": edges,

        "weak_components": len(weak),
        "strong_components": len(strong),

        "largest_weak_component": largest_weak,
        "largest_strong_component": largest_strong,

        "largest_strong_component_percent":
            100.0 * largest_strong / nodes,

        "total_directed_length_km":
            math.fsum(lengths) / 1000,

        "minimum_edge_length_m": min(lengths),
        "maximum_edge_length_m": max(lengths),

        "mean_edge_length_m":
            math.fsum(lengths) / edges,

        "geographic_bounds": {
            "minimum_latitude": min(latitudes),
            "maximum_latitude": max(latitudes),
            "minimum_longitude": min(longitudes),
            "maximum_longitude": max(longitudes),
        },
    }


def main():

    print("=" * 75)
    print("M4.2.3b - CITY NETWORK EXPANSION")
    print("=" * 75)

    config = load_config()

    require(
        OLD_RAW.is_file(),
        "Original raw graph is missing.",
    )

    require(
        OLD_BASELINE.is_file(),
        "Original baseline is missing.",
    )

    old_hashes = {
        "raw": sha256_file(OLD_RAW),
        "baseline": sha256_file(OLD_BASELINE),
    }

    old_graph = load_enriched_graph(
        OLD_BASELINE
    )

    old_summary = summarize_graph(
        old_graph
    )

    print("\nORIGINAL NETWORK")
    print("Nodes:", old_summary["nodes"])
    print("Edges:", old_summary["edges"])

    graph, source = download_or_load(
        config
    )

    new_summary = summarize_graph(
        graph
    )

    require(
        new_summary["nodes"]
        > old_summary["nodes"],
        "Expanded network has not grown.",
    )

    require(
        new_summary["edges"]
        > old_summary["edges"],
        "Expanded edge count has not grown.",
    )

    old_bounds = old_summary["geographic_bounds"]
    new_bounds = new_summary["geographic_bounds"]

    bounds_expanded = (
        new_bounds["minimum_latitude"]
        <= old_bounds["minimum_latitude"]

        and new_bounds["maximum_latitude"]
        >= old_bounds["maximum_latitude"]

        and new_bounds["minimum_longitude"]
        <= old_bounds["minimum_longitude"]

        and new_bounds["maximum_longitude"]
        >= old_bounds["maximum_longitude"]
    )

    require(
        bounds_expanded,
        "Geographic coverage did not expand.",
    )

    raw_path = ROOT / config["graphml_path"]

    metadata = {
        "map_id": config["map_id"],
        "source": "OpenStreetMap",
        "loaded_from": source,
        "validated_at_utc":
            datetime.now(timezone.utc).isoformat(),
        "osmnx_version": ox.__version__,
        "configuration": config,
        "sha256": sha256_file(raw_path),
        "network": new_summary,
        "reference_visualization_only": True,
    }

    metadata_path = (
        ROOT / config["metadata_path"]
    )

    write_json(
        metadata_path,
        metadata,
    )

    print("\nEXPANDED NETWORK")
    print("Nodes:", new_summary["nodes"])
    print("Edges:", new_summary["edges"])
    print("Graph validation: PASSED")

    optimization_config = (
        load_optimization_config()
    )

    baseline = enrich_graph(
        graph,
        optimization_config,
    )

    processed_path = (
        ROOT / config["processed_path"]
    )

    processed_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    ox.save_graphml(
        baseline,
        filepath=processed_path,
    )

    reloaded = load_enriched_graph(
        processed_path
    )

    require(
        reloaded.number_of_nodes()
        == graph.number_of_nodes(),
        "Node count changed after serialization.",
    )

    require(
        reloaded.number_of_edges()
        == graph.number_of_edges(),
        "Edge count changed after serialization.",
    )

    feasible_count = 0

    for _, _, _, data in reloaded.edges(
        keys=True,
        data=True,
    ):

        require(
            float(data["risk"]) == 0.0,
            "Unexpected baseline risk.",
        )

        require(
            data["is_open"] is True,
            "Unexpected baseline closure.",
        )

        require(
            data["feasible"] is True,
            "Unexpected baseline infeasibility.",
        )

        expected_cost = (
            optimization_config.distance_weight
            * float(data["length"])
            / optimization_config.distance_reference_m
        )

        require(
            math.isclose(
                float(data["combined_cost"]),
                expected_cost,
                rel_tol=1e-9,
                abs_tol=1e-8,
            ),
            "Baseline objective mismatch.",
        )

        feasible_count += 1

    require(
        sha256_file(OLD_RAW)
        == old_hashes["raw"],
        "Original raw network was modified.",
    )

    require(
        sha256_file(OLD_BASELINE)
        == old_hashes["baseline"],
        "Original baseline was modified.",
    )

    old_node_ids = set(old_graph.nodes)
    new_node_ids = set(graph.nodes)

    common_nodes = len(
        old_node_ids & new_node_ids
    )

    summary = {
        "stage": "M4.2.3b",

        "simulation_only": True,
        "map_id": config["map_id"],
        "source": source,

        "original_distance_m": 1000,
        "expanded_distance_m": 5000,

        "original_network": old_summary,
        "expanded_network": new_summary,

        "node_growth_factor":
            new_summary["nodes"]
            / old_summary["nodes"],

        "edge_growth_factor":
            new_summary["edges"]
            / old_summary["edges"],

        "common_node_ids": common_nodes,

        "original_node_overlap_percent":
            100.0 * common_nodes
            / old_summary["nodes"],

        "expanded_baseline_feasible_edges":
            feasible_count,

        "raw_file_bytes":
            raw_path.stat().st_size,

        "processed_file_bytes":
            processed_path.stat().st_size,

        "raw_sha256":
            sha256_file(raw_path),

        "processed_sha256":
            sha256_file(processed_path),

        "geographic_bounds_expanded": True,
        "original_network_preserved": True,
        "serialization_validated": True,

        "full_city_coverage_verified": False,
        "physical_hazard_model": False,
        "real_world_safety_validated": False,

        "validation_failures": 0,
        "expansion_passed": True,
    }

    output = (
        REPORT_DIR
        / "city_network_expansion_summary.json"
    )

    write_json(
        output,
        summary,
    )

    print("\nFINAL SUMMARY")
    print(json.dumps(summary, indent=4))

    print("\nSaved raw network:", raw_path)
    print("Saved baseline:", processed_path)
    print("Saved metadata:", metadata_path)
    print("Saved summary:", output)

    print("\nOriginal V1 preservation: PASSED")
    print("City network expansion: PASSED")


if __name__ == "__main__":
    main()
