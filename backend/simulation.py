from functools import lru_cache
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.components.spatial_dashboard import load_network
from app.services.temporal_spatial_simulation import (
    run_temporal_spatial_simulation,
)
from src.multi_scenario_loader import load_all_scenarios


router = APIRouter(prefix="/api", tags=["Simulation"])


@lru_cache(maxsize=1)
def get_network():
    return load_network()


@router.get("/simulation/network")
def network_info():

    graph = get_network()

    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "simulation_only": True,
        "abstract_network": True,
    }


@router.get("/simulation/run")
def run_simulation(
    scenario_id: str = "fire_increasing_v1",
    source_index: int = Query(0, ge=0),
    target_index: int = Query(399, ge=0),
    radius: float = Query(600, ge=100, le=2000),
    risk_weight: float = Query(0.6, ge=0, le=1),
    algorithm: Literal["Dijkstra", "A*"] = "Dijkstra",
    policy: Literal[
        "Always Best",
        "Threshold Based",
    ] = "Threshold Based",
    threshold: float = Query(0.05, ge=0, le=0.2),
):

    scenarios = load_all_scenarios()

    if scenario_id not in scenarios:
        raise HTTPException(
            status_code=400,
            detail="Unknown scenario",
        )

    graph = get_network().copy()

    nodes = list(graph.nodes)

    if max(source_index, target_index) >= len(nodes):
        raise HTTPException(
            status_code=400,
            detail="Invalid node index",
        )

    if source_index == target_index:
        raise HTTPException(
            status_code=400,
            detail="Source and target must be different",
        )

    source = nodes[source_index]
    target = nodes[target_index]

    result = run_temporal_spatial_simulation(
        graph=graph,
        source=source,
        target=target,
        scenario_id=scenario_id,
        center_x=950.0,
        center_y=950.0,
        radius=radius,
        risk_weight=risk_weight,
        algorithm=algorithm,
        policy_name=policy,
        threshold=threshold,
    )

    records = result["records"]

    node_ids = list(graph.nodes)
    node_indices = {
        node: i for i, node in enumerate(node_ids)
    }

    edge_ids = list(graph.edges(keys=True))
    edge_indices = {
        edge: i for i, edge in enumerate(edge_ids)
    }

    def coordinates(node):
        data = graph.nodes[node]

        if "x" in data and "y" in data:
            return [float(data["x"]), float(data["y"])]

        if "pos" in data:
            return list(map(float, data["pos"]))

        raise ValueError("Missing node coordinates")

    visual_network = {
        "nodes": [
            coordinates(node) for node in node_ids
        ],
        "edges": [
            [node_indices[u], node_indices[v]]
            for u, v, key in edge_ids
        ],
        "source": source_index,
        "target": target_index,
        "center": [950.0, 950.0],
        "radius": radius,
    }

    visual_frames = []

    for record, snapshot in zip(
        records, result["snapshots"], strict=True
    ):
        visual_frames.append({
            "step": record["step"],
            "intensity": record["intensity"],
            "risks": [
                float(snapshot["risks"][edge])
                for edge in edge_ids
            ],
            "selected_edges": [
                edge_indices[tuple(edge)]
                for edge in (snapshot["selected_path"] or [])
            ],
        })


    return {
        "scenario_id": scenario_id,
        "algorithm": algorithm,
        "policy": policy,
        "source": str(source),
        "target": str(target),
        "risk_weight": risk_weight,
        "distance_weight": 1.0 - risk_weight,
        "threshold": threshold,
        "records": records,
        "network": visual_network,
        "frames": visual_frames,
        "steps": len(records),
        "simulation_only": True,
        "abstract_network": True,
    }
