import math


EARTH_RADIUS_M = 6_371_009.0


def haversine_distance(
    lat1, lon1, lat2, lon2
):
    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return (
        2 * EARTH_RADIUS_M
        * math.asin(math.sqrt(a))
    )


def zero_heuristic(node):
    return 0.0


def create_admissible_heuristic(
    graph,
    target,
):

    if target not in graph:
        raise ValueError(
            "Target node does not exist."
        )

    coordinates = {}

    crs = str(
        graph.graph.get("crs", "")
    ).lower()

    if crs != "epsg:4326":
        return zero_heuristic, 0.0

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
                return zero_heuristic, 0.0

            coordinates[node] = (lat, lon)

        except (KeyError, ValueError, TypeError):

            return zero_heuristic, 0.0

    minimum_ratio = math.inf

    for u, v, key, data in graph.edges(
        keys=True,
        data=True,
    ):

        if data["feasible"] is not True:
            continue

        cost = float(data["combined_cost"])

        if not math.isfinite(cost) or cost < 0:

            raise ValueError(
                "Invalid edge cost."
            )

        direct_distance = haversine_distance(
            *coordinates[u],
            *coordinates[v],
        )

        if direct_distance > 0:

            ratio = cost / direct_distance

            minimum_ratio = min(
                minimum_ratio,
                ratio,
            )

    if not math.isfinite(minimum_ratio):

        return zero_heuristic, 0.0

    # Small numerical safety margin.
    factor = max(
        0.0,
        minimum_ratio * (1.0 - 1e-12),
    )

    target_coordinates = coordinates[target]

    cache = {}

    def heuristic(node):

        if node not in cache:

            cache[node] = (
                factor
                * haversine_distance(
                    *coordinates[node],
                    *target_coordinates,
                )
            )

        return cache[node]

    return heuristic, factor