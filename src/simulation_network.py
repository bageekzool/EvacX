import math
import random

import networkx as nx


def create_simulation_network(
    rows=20,
    columns=20,
    spacing=100.0,
    seed=42,
):

    if type(rows) is not int or rows < 2:
        raise ValueError("Invalid row count.")

    if type(columns) is not int or columns < 2:
        raise ValueError("Invalid column count.")

    if not math.isfinite(spacing) or spacing <= 0:
        raise ValueError("Invalid spacing.")

    rng = random.Random(seed)

    graph = nx.MultiDiGraph()

    graph.graph.update({
        "simulation_only": True,
        "coordinate_system": "synthetic_cartesian",
        "rows": rows,
        "columns": columns,
        "spacing": spacing,
        "seed": seed,
    })

    for row in range(rows):

        for column in range(columns):

            node_id = row * columns + column

            x = (
                column * spacing
                + rng.uniform(-0.15, 0.15) * spacing
            )

            y = (
                row * spacing
                + rng.uniform(-0.15, 0.15) * spacing
            )

            graph.add_node(
                node_id,
                x=x,
                y=y,
                row=row,
                column=column,
            )

    def connect(first, second):

        a = graph.nodes[first]
        b = graph.nodes[second]

        length = math.hypot(
            b["x"] - a["x"],
            b["y"] - a["y"],
        )

        graph.add_edge(
            first,
            second,
            key=0,
            length=length,
        )

        graph.add_edge(
            second,
            first,
            key=0,
            length=length,
        )

    for row in range(rows):

        for column in range(columns):

            node_id = row * columns + column

            if column < columns - 1:

                connect(
                    node_id,
                    node_id + 1,
                )

            if row < rows - 1:

                connect(
                    node_id,
                    node_id + columns,
                )

    return graph


def validate_simulation_network(graph):

    if not isinstance(graph, nx.MultiDiGraph):
        raise TypeError("Expected MultiDiGraph.")

    if graph.number_of_nodes() < 2:
        raise ValueError("Insufficient nodes.")

    if graph.graph.get("simulation_only") is not True:
        raise ValueError("Expected synthetic network.")

    if not nx.is_strongly_connected(graph):
        raise ValueError("Network is not connected.")

    for _, data in graph.nodes(data=True):

        for axis in ("x", "y"):

            if not math.isfinite(data[axis]):
                raise ValueError("Invalid coordinates.")

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        length = data["length"]

        if not math.isfinite(length) or length <= 0:
            raise ValueError("Invalid edge length.")

        expected_length = math.hypot(
            graph.nodes[v]["x"] - graph.nodes[u]["x"],
            graph.nodes[v]["y"] - graph.nodes[u]["y"],
        )

        if not math.isclose(
            length,
            expected_length,
            rel_tol=1e-9,
        ):
            raise ValueError("Length mismatch.")

    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "strongly_connected": True,
        "simulation_only": True,
        "validation_passed": True,
    }


def get_edge_midpoints(graph):

    midpoints = {}

    for u, v, key in graph.edges(keys=True):

        first = graph.nodes[u]
        second = graph.nodes[v]

        midpoints[(u, v, key)] = (
            (first["x"] + second["x"]) / 2,
            (first["y"] + second["y"]) / 2,
        )

    return midpoints
