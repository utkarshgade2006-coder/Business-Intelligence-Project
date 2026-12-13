# Predictive Maintenance Dashboard with Real-Time Alerts

A runnable educational end-to-end predictive-maintenance demo. It generates streaming equipment telemetry, trains a binary Random Forest classifier to estimate whether a machine will fail within the next 24 hours, serves predictions through FastAPI, and displays live metrics and alerts in Streamlit.

## Architecture

```text
Synthetic sensor generator
        |
        v
  telemetry.jsonl  --->  FastAPI model service (/predict)
        |                         |
        v                         v
 Streamlit dashboard <--- failure probability
        |
        +---- threshold alert (webhook or local alert log)
```

This demo uses a simulated stream instead of Kafka so it can run on a laptop without external infrastructure. The generator produces six metrics: temperature, vibration, pressure, RPM, current, and operating hours. The same pipeline can be adapted to Kafka by replacing the JSONL reader with a Kafka consumer.

## Requirements

- Docker Desktop / Docker Engine with Docker Compose, OR Python 3.10+
- Internet access only if installing Python packages for a local run

## Run with Docker

From this folder:

```bash
docker compose up --build
```

Open:
- Dashboard: http://localhost:8501
- Model API docs: http://localhost:8000/docs
- API health: http://localhost:8000/health

The model is trained automatically when the API container starts. The dashboard creates simulated telemetry and polls the API.

Stop:

```bash
docker compose down
```

## Run locally (without Docker)

Terminal 1:

```bash
pip install -r requirements.txt
python train_model.py
uvicorn api:app --host 0.0.0.0 --port 8000
```

Terminal 2:

```bash
pip install streamlit requests pandas numpy
streamlit run dashboard.py
```

## Alerting

When probability is greater than or equal to `ALERT_THRESHOLD` (default `0.70`), the dashboard records an alert in `data/alerts.jsonl`. If `ALERT_WEBHOOK_URL` is set, it also sends a JSON POST webhook. Configure these environment variables in `docker-compose.yml` or your deployment environment:

- `ALERT_THRESHOLD=0.70`
- `ALERT_WEBHOOK_URL=https://your-approved-webhook-endpoint`

No real SMS/email is sent by default. A webhook can be connected to an approved email/SMS provider.

## Model and label

The training script creates a reproducible synthetic historical dataset. The target `failure_24h` is a binary label representing a simulated failure within 24 hours. A Random Forest classifier is trained and saved as `model/model.joblib`. This demonstrates the workflow; it is not a validated industrial model.

## Data quality and operational safeguards

- Missing values: training and inference pipelines use median imputation.
- Sensor drift: the dashboard shows recent values; in production, monitor rolling means/standard deviations and compare them with a baseline. Retrain only after investigating drift.
- High-velocity streams: JSONL is suitable for a small demo only. Use Kafka partitions, consumer groups, schema validation, backpressure, and a durable time-series store for production.
- Alert fatigue: use a threshold, cooldown/deduplication, and maintenance acknowledgement in a production implementation.
- Reliability: add authentication, TLS, persistent volumes, structured logs, metrics, retries, and model/version tracking before production use.

## Project files

- `generate_data.py` — synthetic sensor stream generator
- `train_model.py` — creates labeled history, trains/evaluates/saves model
- `api.py` — FastAPI prediction service
- `dashboard.py` — Streamlit live dashboard and alert handling
- `requirements.txt`, `Dockerfile`, `docker-compose.yml`
- `runbook.md` — deployment and troubleshooting runbook

## Important limitation

The data and labels are synthetic. Reported probabilities are model outputs, not calibrated real-world failure probabilities. Do not use this demo to make safety-critical maintenance decisions without real labeled data, validation, calibration, and engineering review.
