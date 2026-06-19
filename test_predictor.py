from trafficore_flask.datasets import DatasetRepository
from trafficore_flask.models import ScenarioType
from trafficore_flask.predictor import TrafficPredictor


def test_forecast_returns_valid_output() -> None:
    repo = DatasetRepository("data")
    segment = repo.road_segments()[0]
    observation = repo.latest_observation(segment.segment_id)
    assert observation is not None

    result = TrafficPredictor(repo).forecast(segment, observation, 30, ScenarioType.NORMAL)

    assert result.predicted_speed_kmh > 0
    assert 0 <= result.accident_risk <= 1
    assert result.recommendations

