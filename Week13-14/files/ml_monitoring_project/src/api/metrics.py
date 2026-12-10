"""Prometheus metrics. Names follow the convention: base unit, _total for counters."""

from prometheus_client import Counter, Gauge, Histogram

REQUESTS = Counter("api_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram(
    "api_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)
PREDICTION_SCORE = Histogram(
    "prediction_score",
    "Predicted churn probability",
    buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)
PREDICTIONS_BY_RISK = Counter("predictions_by_risk_total", "Predictions by risk band", ["risk"])
MODEL_INFO = Gauge("model_info", "Loaded model (value is always 1)", ["version"])
