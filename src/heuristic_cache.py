import math

from time import perf_counter

from src.heuristics import (
    haversine_distance,
    zero_heuristic,
)


class GeographicCache:

    def __init__(self, graph):

        start = perf_counter()

        self.coordinates = {}
        self.edge_distances = {}

        self.valid = False

        crs = str(
            graph.graph.get("crs", "")
        ).lower()

        if crs != "epsg:4326":

            self.preprocessing_ms = (
                perf_counter() - start
            ) * 1000

            return

        for node, data in graph.nodes(data=True):

            try:

                lat = float(data["y"])
                lon = float(data["x"])

                if not (
                    math.isfinite(lat)
                    and math.isfinite(lon)
                    and -90 <= lat <= 90
                    and -180 <= lon <= 180
                ):

                    self.preprocessing_ms = (
                        perf_counter() - start
                    ) * 1000

                    return

                self.coordinates[node] = (
                    lat, lon
                )

            except (KeyError, ValueError, TypeError):

                self.preprocessing_ms = (
                    perf_counter() - start
                ) * 1000

                return

        for u, v, key in graph.edges(keys=True):

            self.edge_distances[(u, v, key)] = (
                haversine_distance(
                    *self.coordinates[u],
                    *self.coordinates[v],
                )
            )

        self.valid = True

        self.preprocessing_ms = (
            perf_counter() - start
        ) * 1000

    def is_compatible(self, graph):

        if not self.valid:
            return False

        if str(
            graph.graph.get("crs", "")
        ).lower() != "epsg:4326":

            return False

        if graph.number_of_nodes() != len(
            self.coordinates
        ):

            return False

        try:

            for node, data in graph.nodes(data=True):

                coordinates = (
                    float(data["y"]),
                    float(data["x"]),
                )

                if coordinates != (
                    self.coordinates.get(node)
                ):

                    return False

        except (KeyError, TypeError, ValueError):

            return False

        for edge in graph.edges(keys=True):

            if edge not in self.edge_distances:
                return False

        return True

    def calculate_factor(self, graph):

        minimum_ratio = math.inf

        for u, v, key, data in graph.edges(
            keys=True,
            data=True,
        ):

            if data["feasible"] is not True:
                continue

            cost = float(
                data["combined_cost"]
            )

            if not math.isfinite(cost) or cost < 0:

                raise ValueError(
                    "Invalid edge cost."
                )

            direct_distance = (
                self.edge_distances[(u, v, key)]
            )

            if direct_distance > 0:

                minimum_ratio = min(
                    minimum_ratio,
                    cost / direct_distance,
                )

        if not math.isfinite(minimum_ratio):
            return 0.0

        return max(
            0.0,
            minimum_ratio * (1.0 - 1e-12),
        )

    def create_heuristic(self, graph, target):

        if target not in graph:

            raise ValueError(
                "Target node does not exist."
            )

        if not self.is_compatible(graph):

            return zero_heuristic, 0.0

        factor = self.calculate_factor(graph)

        target_coordinates = (
            self.coordinates[target]
        )

        cache = {}

        def heuristic(node):

            if node not in cache:

                cache[node] = (
                    factor
                    * haversine_distance(
                        *self.coordinates[node],
                        *target_coordinates,
                    )
                )

            return cache[node]

        return heuristic, factor

    def summary(self):

        return {
            "valid": self.valid,
            "cached_nodes": len(
                self.coordinates
            ),
            "cached_edges": len(
                self.edge_distances
            ),
            "preprocessing_ms":
                self.preprocessing_ms,
        }