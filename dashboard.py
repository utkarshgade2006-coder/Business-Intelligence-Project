import json, os, time
from datetime import datetime, timezone
import pandas as pd
import requests
import streamlit as st
from generate_data import sample_sensor_row, METRICS

API_URL = os.getenv("API_URL", "http://localhost:8000")
THRESHOLD = float(os.getenv("ALERT_THRESHOLD", "0.70"))
ALERT_LOG = "data/alerts.jsonl"

st.set_page_config(page_title="Predictive Maintenance", page_icon="🛠️", layout="wide")
st.title("🛠️ Predictive Maintenance Dashboard")
st.caption("Live simulated telemetry • 24-hour failure-risk estimate • automated threshold alerts")

if "history" not in st.session_state:
    st.session_state.history = []
if "last_alert_time" not in st.session_state:
    st.session_state.last_alert_time = 0.0

with st.sidebar:
    st.header("Stream controls")
    interval = st.slider("Refresh interval (seconds)", 2, 15, 3)
    auto_refresh = st.toggle("Auto-refresh", value=True)
    st.write(f"Alert threshold: **{THRESHOLD:.0%}**")
    st.info("Synthetic demo data. Not for safety-critical decisions.")

row = sample_sensor_row()
# Retain a short history for charts.
st.session_state.history.append(row)
st.session_state.history = st.session_state.history[-120:]

try:
    response = requests.post(f"{API_URL}/predict", json={k: row.get(k) for k in METRICS}, timeout=4)
    response.raise_for_status()
    prediction = response.json()
    probability = prediction["failure_probability_24h"]
except Exception as exc:
    st.error(f"Prediction API unavailable: {exc}")
    probability = None
    prediction = {}

if probability is not None:
    c1, c2, c3 = st.columns(3)
    c1.metric("Failure probability (next 24h)", f"{probability:.1%}")
    c2.metric("Risk status", prediction["prediction"])
    c3.metric("Alert threshold", f"{THRESHOLD:.0%}")
    st.progress(min(max(probability, 0.0), 1.0))

    if probability >= THRESHOLD:
        st.error("⚠️ HIGH-RISK ALERT: Inspect equipment and follow the site's maintenance procedure.")
        now = time.time()
        # Cooldown prevents repeated alerts for the same continuous high-risk period.
        if now - st.session_state.last_alert_time >= 60:
            alert = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "machine_id": row["machine_id"],
                "probability": probability,
                "threshold": THRESHOLD,
                "sensor_reading": row
            }
            os.makedirs("data", exist_ok=True)
            with open(ALERT_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(alert) + "\n")
            webhook = os.getenv("ALERT_WEBHOOK_URL")
            if webhook:
                try:
                    requests.post(webhook, json=alert, timeout=5).raise_for_status()
                except Exception as exc:
                    st.warning(f"Webhook delivery failed; local alert was logged: {exc}")
            st.session_state.last_alert_time = now
    else:
        st.success("No alert: predicted risk is below the configured threshold.")

st.subheader("Live sensor values")
metric_cols = st.columns(3)
units = {"temperature_c":"°C", "vibration_mm_s":"mm/s", "pressure_bar":"bar",
         "rpm":"RPM", "current_a":"A", "operating_hours":"h"}
for i, metric in enumerate(METRICS):
    value = row.get(metric)
    metric_cols[i % 3].metric(metric.replace("_", " ").title(),
                              "Missing" if value is None else f"{value} {units[metric]}")

history = pd.DataFrame(st.session_state.history)
st.subheader("Sensor trends")
if not history.empty:
    chart_cols = st.multiselect("Choose metrics", METRICS, default=METRICS[:3])
    if chart_cols:
        st.line_chart(history.set_index("timestamp")[chart_cols])
    st.dataframe(history.tail(10), use_container_width=True)

st.caption("Alert records are appended to data/alerts.jsonl. High-risk alerts have a 60-second cooldown.")
if auto_refresh:
    time.sleep(interval)
    st.rerun()
