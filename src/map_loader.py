import json
from datetime import datetime, timezone
from pathlib import Path

import networkx as nx
import osmnx as ox


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "map_config.json"


def load_config():
    with CONFIG_PATH.open(
        "r", encoding="utf-8-sig"
    ) as file:
        return json.load(file)


def download_or_load_graph(config):
    graph_path = PROJECT_ROOT / config["graphml_path"]
    metadata_path = PROJECT_ROOT / config["metadata_path"]

    graph_path.parent.mkdir(parents=True, exist_ok=True)

    ox.settings.use_cache = True
    ox.settings.cache_folder = PROJECT_ROOT / "cache"
    ox.settings.log_console = True
    ox.settings.requests_timeout = 180

    if graph_path.exists():
        print("\nLoading existing GraphML file...")

        graph = ox.io.load_graphml(filepath=graph_path)

        return graph, "LOCAL_FILE"

    print("\nDownloading OpenStreetMap road network...")

    center_point = (
        config["center_latitude"],
        config["center_longitude"],
    )

    graph = ox.graph.graph_from_point(
        center_point=center_point,
        dist=config["distance_m"],
        dist_type="bbox",
        network_type=config["network_type"],
        simplify=config["simplify"],
        retain_all=config["retain_all"],
    )

    if graph.number_of_nodes() == 0:
        raise ValueError("Downloaded graph has no nodes.")

    if graph.number_of_edges() == 0:
        raise ValueError("Downloaded graph has no edges.")

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Expected a MultiDiGraph.")

    ox.io.save_graphml(
        graph,
        filepath=graph_path,
    )

    metadata = {
        "map_id": config["map_id"],
        "downloaded_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "source": "OpenStreetMap contributors",
        "license_url": (
            "https://www.openstreetmap.org/copyright"
        ),
        "osmnx_version": ox.__version__,
        "networkx_version": nx.__version__,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "configuration": config,
    }

    with metadata_path.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4,
            ensure_ascii=False,
        )

    return graph, "OSM_DOWNLOAD"


def print_graph_summary(graph, config, source):
    print("\n" + "=" * 60)
    print("ROAD NETWORK SUMMARY")
    print("=" * 60)

    print("Map ID:", config["map_id"])
    print("City:", config["city"])
    print("Source:", source)
    print("Graph type:", type(graph).__name__)
    print("Directed:", graph.is_directed())
    print("Multigraph:", graph.is_multigraph())
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())
    print("CRS:", graph.graph.get("crs"))

    print("\nGraphML file:")
    print(PROJECT_ROOT / config["graphml_path"])

    print("\nMap loading: PASSED")
    print("=" * 60)


def main():
    config = load_config()

    graph, source = download_or_load_graph(config)

    print_graph_summary(
        graph,
        config,
        source,
    )


if __name__ == "__main__":
    main()