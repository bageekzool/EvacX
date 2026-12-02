from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import networkx as nx
import osmnx as ox

from src.map_loader import (
    load_config,
    download_or_load_graph,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

FIGURES_DIR = (
    PROJECT_ROOT / "reports" / "figures"
)


def save_figure(fig, ax, filename, title, legend=None):

    FIGURES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    ax.set_title(
        title,
        color="white",
        fontsize=16,
        pad=18,
    )

    if legend:
        ax.legend(
            handles=legend,
            loc="upper right",
            facecolor="#17212b",
            edgecolor="#64748b",
            labelcolor="white",
            fontsize=9,
        )

    fig.text(
        0.02,
        0.02,
        "Data: © OpenStreetMap contributors | "
        "openstreetmap.org/copyright",
        color="#94a3b8",
        fontsize=8,
    )

    output_path = FIGURES_DIR / filename

    fig.savefig(
        output_path,
        dpi=250,
        bbox_inches="tight",
        facecolor=fig.get_facecolor(),
    )

    plt.close(fig)

    print(f"Figure saved: {output_path}")


def plot_full_network(graph):

    fig, ax = ox.plot_graph(
        graph,
        figsize=(12, 12),
        bgcolor="#101820",
        node_color="#38bdf8",
        node_size=7,
        edge_color="#cbd5e1",
        edge_linewidth=0.9,
        show=False,
        close=False,
    )

    save_figure(
        fig,
        ax,
        "01_full_road_network.png",
        "Kirsehir - Full Road Network",
    )


def plot_connected_components(graph):

    components = list(
        nx.strongly_connected_components(graph)
    )

    largest_component = max(
        components,
        key=len,
    )

    node_colors = [
        "#22c55e"
        if node in largest_component
        else "#ef4444"
        for node in graph.nodes()
    ]

    edge_colors = [
        "#64748b"
        if (
            u in largest_component
            and v in largest_component
        )
        else "#ef4444"
        for u, v, key in graph.edges(keys=True)
    ]

    fig, ax = ox.plot_graph(
        graph,
        figsize=(12, 12),
        bgcolor="#101820",
        node_color=node_colors,
        node_size=12,
        edge_color=edge_colors,
        edge_linewidth=1.0,
        show=False,
        close=False,
    )

    legend = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor="#22c55e",
            markersize=8,
            label="Largest strongly connected component",
        ),
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor="#ef4444",
            markersize=8,
            label="Other components",
        ),
    ]

    save_figure(
        fig,
        ax,
        "02_connected_components.png",
        "Kirsehir - Connected Components",
        legend,
    )


def plot_road_directions(graph):

    edge_colors = [
        "#f59e0b"
        if data.get("oneway") is True
        else "#94a3b8"
        for u, v, key, data in graph.edges(
            keys=True,
            data=True,
        )
    ]

    edge_widths = [
        1.8
        if data.get("oneway") is True
        else 0.8
        for u, v, key, data in graph.edges(
            keys=True,
            data=True,
        )
    ]

    fig, ax = ox.plot_graph(
        graph,
        figsize=(12, 12),
        bgcolor="#101820",
        node_size=0,
        edge_color=edge_colors,
        edge_linewidth=edge_widths,
        show=False,
        close=False,
    )

    legend = [
        Line2D(
            [0], [0],
            color="#f59e0b",
            linewidth=3,
            label="One-way edges",
        ),
        Line2D(
            [0], [0],
            color="#94a3b8",
            linewidth=2,
            label="Other edges",
        ),
    ]

    save_figure(
        fig,
        ax,
        "03_road_directions.png",
        "Kirsehir - Road Direction Classification",
        legend,
    )


def main():

    config = load_config()

    graph, source = download_or_load_graph(
        config
    )

    print("\n" + "=" * 60)
    print("ROAD NETWORK VISUALIZATION")
    print("=" * 60)

    print("Source:", source)
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    print("\nGenerating full road network...")
    plot_full_network(graph)

    print("\nGenerating connected components...")
    plot_connected_components(graph)

    print("\nGenerating road direction classification...")
    plot_road_directions(graph)

    print("\nVisualization: PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()