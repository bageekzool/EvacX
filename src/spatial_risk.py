import math
from dataclasses import dataclass

import networkx as nx

from src.heuristics import haversine_distance

from src.risk_model import (
    RiskParameters,
    calculate_spatial_risk,
    combine_risks,
)


def validate_coordinates(latitude, longitude):
    latitude = float(latitude)
    longitude = float(longitude)

    if not math.isfinite(latitude):
        raise ValueError("Invalid latitude.")

    if not math.isfinite(longitude):
        raise ValueError("Invalid longitude.")

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude is out of range.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude is out of range.")

    return latitude, longitude


@dataclass(frozen=True)
class SyntheticRiskSource:

    latitude: float
    longitude: float
    parameters: RiskParameters

    def __post_init__(self):

        latitude, longitude = validate_coordinates(
            self.latitude,
            self.longitude,
        )

        if not isinstance(
            self.parameters,
            RiskParameters,
        ):
            raise TypeError(
                "Expected RiskParameters."
            )

        object.__setattr__(
            self, "latitude", latitude
        )

        object.__setattr__(
            self, "longitude", longitude
        )


def calculate_midpoint(first, second):

    lat1, lon1 = validate_coordinates(*first)
    lat2, lon2 = validate_coordinates(*second)

    # Use the shorter longitude interval.
    delta_lon = (
        (lon2 - lon1 + 180) % 360
    ) - 180

    longitude = (
        (lon1 + delta_lon / 2 + 180) % 360
    ) - 180

    latitude = (lat1 + lat2) / 2

    return latitude, longitude


class SpatialRiskMapper:

    def __init__(self, graph):

        if not isinstance(
            graph, nx.MultiDiGraph
        ):
            raise TypeError(
                "Expected MultiDiGraph."
            )

        crs = str(
            graph.graph.get("crs", "")
        ).lower()

        if crs != "epsg:4326":
            raise ValueError(
                "Expected EPSG:4326 coordinates."
            )

        self.node_coordinates = {}

        self.edge_midpoints = {}

        for node, data in graph.nodes(
            data=True
        ):

            try:

                coordinates = validate_coordinates(
                    data["y"],
                    data["x"],
                )

            except (KeyError, TypeError, ValueError) as error:

                raise ValueError(
                    f"Invalid coordinates for node {node}"
                ) from error

            self.node_coordinates[node] = (
                coordinates
            )

        for u, v, key in graph.edges(
            keys=True
        ):

            self.edge_midpoints[(u, v, key)] = (
                calculate_midpoint(
                    self.node_coordinates[u],
                    self.node_coordinates[v],
                )
            )

    def calculate_edge_risks(self, sources):

        sources = tuple(sources)

        for source in sources:

            if not isinstance(
                source,
                SyntheticRiskSource,
            ):
                raise TypeError(
                    "Invalid synthetic risk source."
                )

        edge_risks = {}

        for edge, midpoint in (
            self.edge_midpoints.items()
        ):

            risks = []

            for source in sources:

                distance = haversine_distance(
                    midpoint[0],
                    midpoint[1],
                    source.latitude,
                    source.longitude,
                )

                risk = calculate_spatial_risk(
                    distance,
                    source.parameters,
                )

                risks.append(risk)

            edge_risks[edge] = combine_risks(
                risks
            )

        return edge_risks

    def summary(self):

        return {
            "cached_nodes": len(
                self.node_coordinates
            ),
            "cached_edges": len(
                self.edge_midpoints
            ),
            "distance_method": (
                "Haversine"
            ),
            "edge_representation": (
                "endpoint_midpoint"
            ),
            "risk_aggregation": "maximum",
        }