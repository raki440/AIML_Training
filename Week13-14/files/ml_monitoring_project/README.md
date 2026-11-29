# Monitoring the churn API (continues the Weeks 11-12 API project)

Structured logs, Prometheus metrics, Grafana dashboards, alert rules, a drift check, and Terraform for the AWS side.

## What is new
| Path | Purpose |
|---|---|
| `src/api/logging_config.py` | JSON logs to stdout, with a `request_id` on every line |
| `src/api/metrics.py` | Prometheus metrics: requests, latency, prediction score, risk band, model version |
| `src/api/main.py` | middleware (request id, metrics, request log line) and `GET /metrics` |
| `src/api/service.py` | records prediction metrics and logs each prediction's features |
| `monitoring/prometheus.yml` | scrapes every `api` replica (Docker DNS discovery) |
| `monitoring/alert_rules.yml` | `ApiDown`, `HighErrorRate`, `HighLatencyP95`, `HighRiskShare` |
| `monitoring/grafana/` | data source, dashboard provider and the "Churn API" dashboard, as files |
| `scripts/traffic.py` | sends requests (some invalid, optionally drifted) |
| `scripts/drift_report.py` | compares logged inputs with the training data (KS test per feature) |
| `infra/terraform/` | ECR repository, GitHub OIDC provider and IAM role (see its README) |

## Run locally
    pip install -r requirements-dev.txt
    python -m pytest
    python -m src.train
    uvicorn src.api.main:app --port 8000
    curl localhost:8000/metrics                          # Prometheus text format
    python scripts/traffic.py --url http://localhost:8000 --n 100

## Full stack with Docker Compose
    docker compose up --build --scale api=3

| URL | What |
|---|---|
| http://localhost:8080 | the API through nginx |
| http://localhost:9090 | Prometheus (Status, Targets: three `churn-api` targets; Alerts) |
| http://localhost:3000 | Grafana, user `admin` / password `admin` (local demo only), dashboard "Churn API" |

    python scripts/traffic.py --url http://localhost:8080 --n 300                       # normal traffic
    python scripts/traffic.py --url http://localhost:8080 --n 300 --login-shift -3      # drifted traffic
    docker compose logs api --no-log-prefix > api.log
    python scripts/drift_report.py --log api.log
    docker compose down -v

Alerts show in the Prometheus Alerts page. No Alertmanager is included, so nothing is sent anywhere.

## Notes
- Logging each prediction's features is what makes the drift check possible. Real services must not log personal data: log only what you need, or sample.
- Tested locally: the API, the tests, and the dashboard and alert queries against a real Prometheus 3.16.0 (with a static target). Not tested: Docker Compose, Prometheus DNS discovery, Grafana (dashboard JSON and provisioning) and the Terraform plan.
- The image tags (`prom/prometheus:v3.16.0`, `grafana/grafana:13.3.2`) were the latest releases when this was written; check they exist on Docker Hub.
- Terraform: validated with `tofu fmt` only.
