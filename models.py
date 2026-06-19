from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class RoadType(StrEnum):
    TOLL = "toll"
    ARTERIAL = "arterial"
    COLLECTOR = "collector"
    LOCAL = "local"


class CongestionLevel(StrEnum):
    SMOOTH = "lancar"
    DENSE = "padat"
    BUSY = "ramai"
    JAMMED = "macet"


class ScenarioType(StrEnum):
    NORMAL = "normal"
    HEAVY_RAIN = "heavy_rain"
    BIG_EVENT = "big_event"
    ROAD_CLOSED = "road_closed"
    VOLUME_SPIKE = "volume_spike"


class RoadSegment(BaseModel):
    segment_id: str
    road_name: str
    city: str
    road_type: RoadType
    length_m: float = Field(gt=0)
    maxspeed_kmh: float = Field(gt=0)
    lanes: int = Field(ge=1)
    has_curve: bool = False
    has_intersection: bool = False
    latitude: float
    longitude: float


class TrafficObservation(BaseModel):
    segment_id: str
    timestamp: datetime
    speed_kmh: float = Field(ge=0)
    volume: int = Field(ge=0)
    density: float = Field(ge=0, le=1)
    weather_desc: str = "Cerah"
    rainfall_mm: float = Field(ge=0)
    visibility_km: float = Field(ge=0)


class ForecastRequest(BaseModel):
    segment_id: str
    horizon_minutes: int = Field(default=30, ge=15, le=60)
    scenario: ScenarioType = ScenarioType.NORMAL


class ScenarioRequest(BaseModel):
    segment_id: str
    horizon_minutes: int = Field(default=30, ge=15, le=60)
    scenario: ScenarioType


class XaiFactor(BaseModel):
    name: str
    contribution: float = Field(ge=0, le=1)
    reason: str


class TrafficForecast(BaseModel):
    segment: RoadSegment
    horizon_minutes: int
    predicted_speed_kmh: float
    predicted_volume: int
    predicted_density: float = Field(ge=0, le=1)
    congestion_level: CongestionLevel
    accident_risk: float = Field(ge=0, le=1)
    estimated_risk_time_minutes: int
    xai_factors: list[XaiFactor]
    recommendations: list[str]


class ScenarioResult(BaseModel):
    baseline: TrafficForecast
    simulated: TrafficForecast
    congestion_delta: float
    risk_delta: float
    summary: str

