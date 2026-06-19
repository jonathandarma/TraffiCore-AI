from functools import lru_cache
from pathlib import Path

import pandas as pd

from trafficore_flask.graph_dataset import GraphTrafficDataset
from trafficore_flask.models import RoadSegment, TrafficObservation


class DatasetRepository:
    def __init__(self, data_dir: str | Path = "data") -> None:
        candidate = Path(data_dir)
        if not candidate.exists() and not candidate.is_absolute():
            candidate = Path(__file__).resolve().parents[3] / candidate
        self.data_dir = candidate

    def road_segments(self) -> list[RoadSegment]:
        frame = pd.read_csv(self.data_dir / "seed_road_segments.csv")
        return [RoadSegment(**record) for record in frame.to_dict(orient="records")]

    def traffic_observations(self) -> list[TrafficObservation]:
        frame = pd.read_csv(self.data_dir / "seed_traffic_observations.csv")
        return [TrafficObservation(**record) for record in frame.to_dict(orient="records")]

    def latest_observation(self, segment_id: str) -> TrafficObservation | None:
        observations = [item for item in self.traffic_observations() if item.segment_id == segment_id]
        if not observations:
            return None
        return sorted(observations, key=lambda item: item.timestamp)[-1]

    def accident_count(self, segment_id: str) -> int:
        frame = pd.read_csv(self.data_dir / "seed_accidents.csv")
        return int((frame["segment_id"] == segment_id).sum())

    def graph_dataset(self) -> GraphTrafficDataset:
        return GraphTrafficDataset(self.data_dir / "traffic_graph.npz")


@lru_cache
def get_repository(data_dir: str = "data") -> DatasetRepository:
    return DatasetRepository(data_dir)

