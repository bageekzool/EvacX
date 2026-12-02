from dataclasses import dataclass

import networkx as nx

from src.scenario_loader import ScenarioDefinition

from src.risk_model import RiskParameters

from src.spatial_risk import (
    SpatialRiskMapper,
    SyntheticRiskSource,
    validate_coordinates,
)

from src.risk_assignment import (
    apply_risk_snapshot,
    summarize_risk_snapshot,
)

from src.optimization_model import OptimizationConfig


@dataclass
class SimulationSnapshot:

    scenario_id: str
    step: int
    intensity: float
    graph: nx.MultiDiGraph
    statistics: dict

    def to_record(self):

        return {
            **self.statistics,
            "scenario_id": self.scenario_id,
            "step": self.step,
            "intensity": self.intensity,
            "simulation_only": True,
        }


class SimulationEngine:

    def __init__(
        self,
        baseline_graph,
        config,
        center_latitude,
        center_longitude,
        radius_m,
    ):

        if not isinstance(
            baseline_graph,
            nx.MultiDiGraph,
        ):
            raise TypeError(
                "Expected MultiDiGraph."
            )

        if not isinstance(
            config,
            OptimizationConfig,
        ):
            raise TypeError(
                "Expected OptimizationConfig."
            )

        latitude, longitude = validate_coordinates(
            center_latitude,
            center_longitude,
        )

        parameters = RiskParameters(
            radius_m=radius_m,
            intensity=0.0,
        )

        self._baseline = baseline_graph.copy()

        self.config = config

        self.center_latitude = latitude
        self.center_longitude = longitude

        self.radius_m = parameters.radius_m

        self.mapper = SpatialRiskMapper(
            self._baseline
        )

    def baseline_graph(self):

        return self._baseline.copy()

    def create_snapshot(
        self,
        scenario,
        step,
    ):

        if not isinstance(
            scenario,
            ScenarioDefinition,
        ):
            raise TypeError(
                "Expected ScenarioDefinition."
            )

        timeline = scenario.create_timeline()

        frame = timeline.frame_at(step)

        parameters = RiskParameters(
            radius_m=self.radius_m,
            intensity=frame.intensity,
        )

        source = SyntheticRiskSource(
            latitude=self.center_latitude,
            longitude=self.center_longitude,
            parameters=parameters,
        )

        risks = self.mapper.calculate_edge_risks(
            [source]
        )

        graph = apply_risk_snapshot(
            self._baseline,
            self.config,
            edge_risks=risks,
        )

        statistics = summarize_risk_snapshot(
            graph
        )

        return SimulationSnapshot(
            scenario_id=scenario.scenario_id,
            step=frame.step,
            intensity=frame.intensity,
            graph=graph,
            statistics=statistics,
        )

    def iter_snapshots(self, scenario):

        if not isinstance(
            scenario,
            ScenarioDefinition,
        ):
            raise TypeError(
                "Expected ScenarioDefinition."
            )

        timeline = scenario.create_timeline()

        for frame in timeline.frames():

            yield self.create_snapshot(
                scenario,
                frame.step,
            )

    def summary(self):

        return {
            "nodes": (
                self._baseline.number_of_nodes()
            ),
            "edges": (
                self._baseline.number_of_edges()
            ),
            "radius_m": self.radius_m,
            "mapper": self.mapper.summary(),
            "simulation_only": True,
        }