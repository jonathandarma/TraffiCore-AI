from dataclasses import dataclass

from trafficore_flask.datasets import DatasetRepository
from trafficore_flask.models import (
    CongestionLevel,
    RoadSegment,
    ScenarioType,
    TrafficForecast,
    TrafficObservation,
    XaiFactor,
)
from trafficore_flask.recommender import RecommendationEngine


@dataclass(frozen=True)
class ScenarioAdjustment:
    speed_multiplier: float
    volume_multiplier: float
    rainfall_addition: float
    visibility_multiplier: float
    road_closed: bool = False


SCENARIO_ADJUSTMENTS: dict[ScenarioType, ScenarioAdjustment] = {
    ScenarioType.NORMAL: ScenarioAdjustment(1.0, 1.0, 0.0, 1.0),
    ScenarioType.HEAVY_RAIN: ScenarioAdjustment(0.72, 1.08, 18.0, 0.45),
    ScenarioType.BIG_EVENT: ScenarioAdjustment(0.78, 1.35, 0.0, 1.0),
    ScenarioType.ROAD_CLOSED: ScenarioAdjustment(0.35, 1.45, 0.0, 1.0, road_closed=True),
    ScenarioType.VOLUME_SPIKE: ScenarioAdjustment(0.82, 1.5, 0.0, 1.0),
}


class TrafficPredictor:
    def __init__(self, repository: DatasetRepository) -> None:
        self.repository = repository
        self.recommender = RecommendationEngine()

    def forecast(
        self,
        segment: RoadSegment,
        observation: TrafficObservation,
        horizon_minutes: int,
        scenario: ScenarioType = ScenarioType.NORMAL,
    ) -> TrafficForecast:
        graph_targets = self._graph_targets(segment.segment_id)
        adjustment = SCENARIO_ADJUSTMENTS[scenario]
        horizon_pressure = 1 + ((horizon_minutes - 15) / 45) * 0.12
        base_speed = graph_targets.get("future_speed_kmh", observation.speed_kmh)
        base_volume = graph_targets.get("future_volume", float(observation.volume))
        base_density = graph_targets.get("future_density", observation.density)

        predicted_volume = int(base_volume * adjustment.volume_multiplier * horizon_pressure)
        predicted_speed = max(
            3.0,
            base_speed
            * adjustment.speed_multiplier
            * (1 - min(0.35, base_density * 0.18)),
        )
        if adjustment.road_closed:
            predicted_speed = min(predicted_speed, 8.0)

        rainfall = observation.rainfall_mm + adjustment.rainfall_addition
        visibility = observation.visibility_km * adjustment.visibility_multiplier
        predicted_density = min(
            1.0,
            base_density * adjustment.volume_multiplier * horizon_pressure
            + min(0.16, rainfall / 120),
        )

        congestion = self._congestion_level(predicted_speed, predicted_density)
        accident_risk, factors = self._accident_risk(
            segment=segment,
            observation=observation,
            predicted_speed=predicted_speed,
            predicted_density=predicted_density,
            rainfall_mm=rainfall,
            visibility_km=visibility,
            scenario=scenario,
        )
        recommendations = self.recommender.recommend(congestion, accident_risk, segment, scenario)
        return TrafficForecast(
            segment=segment,
            horizon_minutes=horizon_minutes,
            predicted_speed_kmh=round(predicted_speed, 2),
            predicted_volume=predicted_volume,
            predicted_density=round(predicted_density, 3),
            congestion_level=congestion,
            accident_risk=round(accident_risk, 3),
            estimated_risk_time_minutes=max(5, min(60, int(horizon_minutes * (1 - accident_risk + 0.35)))),
            xai_factors=factors,
            recommendations=recommendations,
        )

    def _graph_targets(self, segment_id: str) -> dict[str, float]:
        try:
            return self.repository.graph_dataset().latest_node_targets(segment_id)
        except (FileNotFoundError, ValueError, KeyError):
            return {}

    def _accident_risk(
        self,
        *,
        segment: RoadSegment,
        observation: TrafficObservation,
        predicted_speed: float,
        predicted_density: float,
        rainfall_mm: float,
        visibility_km: float,
        scenario: ScenarioType,
    ) -> tuple[float, list[XaiFactor]]:
        accident_history = min(1.0, self.repository.accident_count(segment.segment_id) / 3)
        speed_pressure = min(1.0, predicted_speed / max(segment.maxspeed_kmh, 1))
        rain_pressure = min(1.0, rainfall_mm / 25)
        visibility_pressure = max(0.0, 1 - visibility_km / 10)
        geometry_pressure = 0.25 if segment.has_curve else 0.0
        intersection_pressure = 0.18 if segment.has_intersection else 0.0
        rush_hour_pressure = 0.25 if observation.timestamp.hour in {7, 8, 17, 18, 19} else 0.0
        closure_pressure = 0.25 if scenario == ScenarioType.ROAD_CLOSED else 0.0

        weighted = {
            "Traffic Density": predicted_density * 0.27,
            "Rainfall": rain_pressure * 0.22,
            "Low Visibility": visibility_pressure * 0.16,
            "Speed Pressure": speed_pressure * 0.14,
            "Accident History": accident_history * 0.12,
            "Road Geometry": geometry_pressure * 0.04,
            "Intersection": intersection_pressure * 0.03,
            "Rush Hour": rush_hour_pressure * 0.02,
            "Road Closure": closure_pressure * 0.05,
        }
        risk = min(0.98, 0.12 + sum(weighted.values()))
        factors = [
            XaiFactor(name=name, contribution=round(value, 3), reason=self._reason(name, value))
            for name, value in sorted(weighted.items(), key=lambda item: item[1], reverse=True)
            if value > 0.01
        ]
        return risk, factors[:5]

    def _congestion_level(self, speed_kmh: float, density: float) -> CongestionLevel:
        if density >= 0.9 or speed_kmh <= 12:
            return CongestionLevel.JAMMED
        if density >= 0.78 or speed_kmh <= 22:
            return CongestionLevel.BUSY
        if density >= 0.62 or speed_kmh <= 35:
            return CongestionLevel.DENSE
        return CongestionLevel.SMOOTH

    def _reason(self, name: str, value: float) -> str:
        reasons = {
            "Traffic Density": "Kepadatan tinggi meningkatkan peluang konflik antar kendaraan.",
            "Rainfall": "Hujan memperpanjang jarak pengereman dan menurunkan stabilitas kendaraan.",
            "Low Visibility": "Visibilitas rendah mengurangi waktu reaksi pengemudi.",
            "Speed Pressure": "Kecepatan mendekati batas jalan menaikkan tingkat keparahan risiko.",
            "Accident History": "Ruas ini memiliki riwayat kecelakaan pada data historis.",
            "Road Geometry": "Tikungan menambah kompleksitas manuver kendaraan.",
            "Intersection": "Simpang meningkatkan titik konflik lalu lintas.",
            "Rush Hour": "Jam sibuk meningkatkan volume dan manuver mendadak.",
            "Road Closure": "Penutupan jalan memicu pengalihan dan antrean mendadak.",
        }
        if value <= 0:
            return "Tidak berkontribusi signifikan pada prediksi."
        return reasons.get(name, "Faktor berkontribusi pada peningkatan risiko.")

