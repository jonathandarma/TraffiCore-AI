import os
from typing import Any

from flask import Flask, jsonify, render_template, request
from pydantic import ValidationError

from trafficore_flask.datasets import DatasetRepository, get_repository
from trafficore_flask.models import ForecastRequest, ScenarioRequest
from trafficore_flask.predictor import TrafficPredictor
from trafficore_flask.simulator import ScenarioSimulator


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=os.path.abspath("templates"),
        static_folder=os.path.abspath("static"),
    )

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "app": "TraffiCore AI Flask"})

    @app.get("/health")
    def root_health():
        return jsonify({"status": "ok", "app": "TraffiCore AI Flask"})

    @app.get("/api/roads")
    def roads():
        repo = repository()
        return jsonify([segment.model_dump(mode="json") for segment in repo.road_segments()])

    @app.get("/api/graph/metadata")
    def graph_metadata():
        repo = repository()
        try:
            return jsonify(repo.graph_dataset().metadata)
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 404

    @app.get("/api/traffic/latest/<segment_id>")
    def latest_traffic(segment_id: str):
        repo = repository()
        observation = repo.latest_observation(segment_id)
        if observation is None:
            return jsonify({"error": "Traffic observation not found"}), 404
        return jsonify(observation.model_dump(mode="json"))

    @app.post("/api/forecast")
    def forecast():
        payload, error = parse_payload(ForecastRequest)
        if error is not None:
            return error

        repo = repository()
        segments = {segment.segment_id: segment for segment in repo.road_segments()}
        segment = segments.get(payload.segment_id)
        if segment is None:
            return jsonify({"error": "Road segment not found"}), 404
        observation = repo.latest_observation(payload.segment_id)
        if observation is None:
            return jsonify({"error": "Traffic observation not found"}), 404

        result = TrafficPredictor(repo).forecast(
            segment=segment,
            observation=observation,
            horizon_minutes=payload.horizon_minutes,
            scenario=payload.scenario,
        )
        return jsonify(result.model_dump(mode="json"))

    @app.post("/api/simulate")
    def simulate():
        payload, error = parse_payload(ScenarioRequest)
        if error is not None:
            return error

        repo = repository()
        segments = {segment.segment_id: segment for segment in repo.road_segments()}
        if payload.segment_id not in segments:
            return jsonify({"error": "Road segment not found"}), 404
        try:
            result = ScenarioSimulator(TrafficPredictor(repo)).simulate(
                payload.segment_id,
                payload.scenario,
                payload.horizon_minutes,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        return jsonify(result.model_dump(mode="json"))

    return app


def repository() -> DatasetRepository:
    return get_repository(os.getenv("TRAFFICORE_DATA_DIR", "data"))


def parse_payload(model):
    try:
        return model(**(request.get_json(silent=True) or {})), None
    except ValidationError as exc:
        return None, (jsonify({"error": "Invalid request", "details": exc.errors()}), 422)
