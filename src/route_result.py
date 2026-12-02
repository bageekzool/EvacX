from dataclasses import dataclass, asdict
from typing import Hashable


NodeID = Hashable

EdgeID = tuple[NodeID, NodeID, Hashable]


@dataclass
class RouteResult:

    algorithm: str

    source: NodeID
    target: NodeID

    found: bool

    node_path: list[NodeID]
    edge_path: list[EdgeID]

    total_distance_m: float | None

    total_distance_cost: float | None
    total_risk_cost: float | None
    total_combined_cost: float | None

    maximum_risk: float | None

    expanded_nodes: int
    relaxed_edges: int

    runtime_ms: float

    message: str = ""

    @property
    def number_of_nodes(self):

        return len(self.node_path)

    @property
    def number_of_edges(self):

        return len(self.edge_path)

    def to_dict(self):

        result = asdict(self)

        result["number_of_nodes"] = (
            self.number_of_nodes
        )

        result["number_of_edges"] = (
            self.number_of_edges
        )

        return result


def create_failed_result(
    algorithm,
    source,
    target,
    expanded_nodes=0,
    relaxed_edges=0,
    runtime_ms=0.0,
    message="No feasible route found.",
):

    return RouteResult(
        algorithm=algorithm,
        source=source,
        target=target,

        found=False,

        node_path=[],
        edge_path=[],

        total_distance_m=None,

        total_distance_cost=None,
        total_risk_cost=None,
        total_combined_cost=None,

        maximum_risk=None,

        expanded_nodes=expanded_nodes,
        relaxed_edges=relaxed_edges,

        runtime_ms=runtime_ms,

        message=message,
    )