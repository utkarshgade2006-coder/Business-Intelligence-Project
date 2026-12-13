# Deployment Runbook

## 1. Pre-deployment checks
1. Install Docker Engine/Desktop and Docker Compose.
2. Confirm ports 8000 and 8501 are available.
3. Review `ALERT_THRESHOLD`; default is 0.70.
4. For outbound notifications, set `ALERT_WEBHOOK_URL` to an approved HTTPS endpoint. Keep secrets in a secret manager, not source control.

## 2. Deploy
```bash
docker compose up --build -d
docker compose ps
```
Wait for the API to finish model training, then check:
```bash
curl http://localhost:8000/health
```
Open `http://localhost:8501`.

## 3. Validate
- Confirm the dashboard displays six sensor metrics.
- Confirm API docs load at `/docs`.
- Submit a test reading through `/predict`.
- To test alert delivery, use approved test telemetry or temporarily lower the threshold in a non-production environment.
- Confirm the alert is appended to `data/alerts.jsonl`; if configured, verify webhook receipt.

## 4. Operations
- Logs: `docker compose logs -f model-api` and `docker compose logs -f dashboard`
- Restart: `docker compose restart`
- Stop: `docker compose down`
- Rebuild after code/config changes: `docker compose up --build -d`

## 5. Troubleshooting
- API not healthy: inspect `model-api` logs; ensure model training completed and `model/model.joblib` is writable.
- Dashboard cannot predict: verify API container is healthy and `API_URL` is `http://model-api:8000` inside Compose.
- No alerts: check the probability, threshold, and 60-second cooldown; inspect `data/alerts.jsonl`.
- Webhook fails: check URL, TLS, credentials, endpoint schema, and outbound network policy.

## 6. Production hardening checklist
- Replace simulated stream with Kafka (topic partitioned by machine ID; consumer groups for scale).
- Store raw events and predictions in durable storage; use schema registry and event-time handling.
- Train on real historical maintenance labels and evaluate by machine/time split to prevent leakage.
- Calibrate probabilities and choose threshold from maintenance capacity and false-negative cost.
- Add drift detection, model registry, scheduled retraining, authentication, TLS, RBAC, secrets management, observability, retries, dead-letter queues, and alert acknowledgement.
- Load test stream throughput and define recovery objectives.
