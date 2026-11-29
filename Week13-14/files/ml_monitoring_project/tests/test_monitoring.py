import json
import logging

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from scripts.drift_report import drift_table, read_features
from src.api.logging_config import JsonFormatter
from src.api.main import create_app
from src.train import make_data, train

RISKY = {
    "tenure_months": 3,
    "monthly_charges": 95,
    "logins_per_week": 1,
    "support_tickets": 4,
    "plan": "basic",
}


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    model_dir = tmp_path_factory.mktemp("models")
    train(model_dir)
    with TestClient(create_app(model_dir)) as test_client:
        yield test_client


def test_metrics_endpoint_exposes_counters_and_model_info(client):
    client.post("/v2/predict", json=RISKY)
    text = client.get("/metrics").text
    assert 'api_requests_total{method="POST",path="/v2/predict",status="200"}' in text
    assert "api_request_duration_seconds_bucket" in text
    assert 'predictions_by_risk_total{risk="high"}' in text
    assert "model_info{" in text


def test_metrics_path_is_not_counted_as_a_request(client):
    client.get("/metrics")
    assert 'path="/metrics"' not in client.get("/metrics").text


def test_422_is_counted_with_its_status(client):
    client.post("/v1/predict", json={**RISKY, "plan": "gold"})
    assert 'status="422"' in client.get("/metrics").text


def test_request_id_is_returned_and_can_be_supplied(client):
    assert client.get("/health").headers["x-request-id"]
    assert (
        client.get("/health", headers={"X-Request-ID": "abc123"}).headers["x-request-id"]
        == "abc123"
    )


def test_json_formatter_includes_extra_fields():
    record = logging.LogRecord("t", logging.INFO, "f", 1, "hello %s", ("x",), None)
    record.status = 200
    entry = json.loads(JsonFormatter().format(record))
    assert entry["message"] == "hello x" and entry["status"] == 200 and "request_id" in entry


def test_drift_table_flags_shifted_feature_only():
    reference = make_data(3000)
    live = make_data(500, seed=7)
    live["logins_per_week"] = live["logins_per_week"] - 3
    flagged = drift_table(live, reference).set_index("feature")["drift"]
    assert flagged["logins_per_week"] and not flagged["tenure_months"]


def test_read_features_ignores_other_lines(tmp_path):
    log = tmp_path / "api.log"
    prediction = {"event": "prediction", "features": {"tenure_months": 3}}
    log.write_text(
        f"api-1  | {json.dumps(prediction)}\nnot json\n" + json.dumps({"event": "request"}) + "\n"
    )
    assert read_features(log).to_dict("records") == [{"tenure_months": 3}]
    assert isinstance(read_features(log), pd.DataFrame)
