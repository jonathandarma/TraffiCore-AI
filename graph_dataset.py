from pathlib import Path
from typing import Any

import numpy as np


class GraphTrafficDataset:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(f"Graph dataset not found: {self.path}")
        self.data = np.load(self.path, allow_pickle=False)

    @property
    def x(self) -> np.ndarray:
        return self.data["x"]

    @property
    def y(self) -> np.ndarray:
        return self.data["y"]

    @property
    def edge_index(self) -> np.ndarray:
        return self.data["edge_index"]

    @property
    def edge_attr(self) -> np.ndarray:
        return self.data["edge_attr"]

    @property
    def adjacency(self) -> np.ndarray:
        return self.data["adjacency"]

    @property
    def node_ids(self) -> list[str]:
        return [str(item) for item in self.data["node_ids"].tolist()]

    @property
    def feature_names(self) -> list[str]:
        return [str(item) for item in self.data["feature_names"].tolist()]

    @property
    def target_names(self) -> list[str]:
        return [str(item) for item in self.data["target_names"].tolist()]

    @property
    def metadata(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "time_steps": int(self.x.shape[0]),
            "nodes": int(self.x.shape[1]),
            "features": int(self.x.shape[2]),
            "targets": int(self.y.shape[2]),
            "edges": int(self.edge_index.shape[1]),
            "node_ids": self.node_ids,
            "feature_names": self.feature_names,
            "target_names": self.target_names,
        }

    def latest_node_targets(self, segment_id: str) -> dict[str, float]:
        node_index = self.node_ids.index(segment_id)
        values = self.y[-1, node_index, :]
        return dict(zip(self.target_names, [float(value) for value in values], strict=True))

