from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_PATH = DATA_DIR / "traffic_graph.npz"

FEATURE_NAMES = np.array(
    [
        "speed_kmh",
        "volume",
        "density",
        "rainfall_mm",
        "visibility_km",
        "maxspeed_kmh",
        "lanes",
        "has_curve",
        "has_intersection",
        "hour_sin",
        "hour_cos",
    ]
)
TARGET_NAMES = np.array(["future_speed_kmh", "future_volume", "future_density"])


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1 = np.radians(lat1)
    phi2 = np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlambda / 2) ** 2
    return float(2 * radius * np.arctan2(np.sqrt(a), np.sqrt(1 - a)))


def build_edges(roads: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    node_count = len(roads)
    distances: list[tuple[int, int, float]] = []
    for source in range(node_count):
        for target in range(node_count):
            if source == target:
                continue
            distance = haversine_km(
                roads.iloc[source]["latitude"],
                roads.iloc[source]["longitude"],
                roads.iloc[target]["latitude"],
                roads.iloc[target]["longitude"],
            )
            if roads.iloc[source]["city"] == roads.iloc[target]["city"] or distance <= 8:
                distances.append((source, target, distance))

    edge_index = np.array([[source, target] for source, target, _ in distances], dtype=np.int64).T
    edge_attr = np.array([[distance] for _, _, distance in distances], dtype=np.float32)
    adjacency = np.zeros((node_count, node_count), dtype=np.float32)
    for source, target, distance in distances:
        adjacency[source, target] = 1 / (1 + distance)
    return edge_index, edge_attr, adjacency


def main() -> None:
    roads = pd.read_csv(DATA_DIR / "seed_road_segments.csv")
    observations = pd.read_csv(DATA_DIR / "seed_traffic_observations.csv")
    observations["timestamp"] = pd.to_datetime(observations["timestamp"])
    node_ids = roads["segment_id"].to_numpy(dtype=str)

    time_index = pd.date_range("2026-06-18T07:00:00", periods=12, freq="15min")
    x = np.zeros((len(time_index), len(node_ids), len(FEATURE_NAMES)), dtype=np.float32)
    y = np.zeros((len(time_index), len(node_ids), len(TARGET_NAMES)), dtype=np.float32)

    latest_by_segment = observations.sort_values("timestamp").groupby("segment_id").tail(1)
    latest_by_segment = latest_by_segment.set_index("segment_id")
    roads_by_segment = roads.set_index("segment_id")

    for time_idx, timestamp in enumerate(time_index):
        hour = timestamp.hour + timestamp.minute / 60
        hour_sin = np.sin(2 * np.pi * hour / 24)
        hour_cos = np.cos(2 * np.pi * hour / 24)
        temporal_pressure = 1 + time_idx * 0.025

        for node_idx, segment_id in enumerate(node_ids):
            road = roads_by_segment.loc[segment_id]
            observation = latest_by_segment.loc[segment_id]
            density = min(1.0, float(observation["density"]) * temporal_pressure)
            volume = float(observation["volume"]) * temporal_pressure
            speed = max(3.0, float(observation["speed_kmh"]) * (1 - (density - 0.5) * 0.18))

            x[time_idx, node_idx, :] = np.array(
                [
                    speed,
                    volume,
                    density,
                    float(observation["rainfall_mm"]),
                    float(observation["visibility_km"]),
                    float(road["maxspeed_kmh"]),
                    float(road["lanes"]),
                    float(bool(road["has_curve"])),
                    float(bool(road["has_intersection"])),
                    hour_sin,
                    hour_cos,
                ],
                dtype=np.float32,
            )
            y[time_idx, node_idx, :] = np.array(
                [
                    max(3.0, speed * (1 - density * 0.08)),
                    volume * 1.04,
                    min(1.0, density * 1.03),
                ],
                dtype=np.float32,
            )

    edge_index, edge_attr, adjacency = build_edges(roads)
    np.savez_compressed(
        OUTPUT_PATH,
        x=x,
        y=y,
        edge_index=edge_index,
        edge_attr=edge_attr,
        adjacency=adjacency,
        node_ids=node_ids,
        feature_names=FEATURE_NAMES,
        target_names=TARGET_NAMES,
    )
    print(f"Saved {OUTPUT_PATH}")
    print(f"x={x.shape}, y={y.shape}, edge_index={edge_index.shape}")


if __name__ == "__main__":
    main()

