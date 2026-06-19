from trafficore_flask.models import ScenarioResult, ScenarioType
from trafficore_flask.predictor import TrafficPredictor


class ScenarioSimulator:
    def __init__(self, predictor: TrafficPredictor) -> None:
        self.predictor = predictor

    def simulate(self, segment_id: str, scenario: ScenarioType, horizon_minutes: int) -> ScenarioResult:
        segments = {segment.segment_id: segment for segment in self.predictor.repository.road_segments()}
        segment = segments[segment_id]
        observation = self.predictor.repository.latest_observation(segment_id)
        if observation is None:
            raise ValueError("Traffic observation not found")

        baseline = self.predictor.forecast(segment, observation, horizon_minutes, ScenarioType.NORMAL)
        simulated = self.predictor.forecast(segment, observation, horizon_minutes, scenario)
        congestion_delta = simulated.predicted_density - baseline.predicted_density
        risk_delta = simulated.accident_risk - baseline.accident_risk
        return ScenarioResult(
            baseline=baseline,
            simulated=simulated,
            congestion_delta=round(congestion_delta, 3),
            risk_delta=round(risk_delta, 3),
            summary=(
                f"Skenario {scenario.value} pada {segment.road_name} menaikkan kepadatan "
                f"{congestion_delta:+.1%} dan risiko kecelakaan {risk_delta:+.1%}."
            ),
        )

