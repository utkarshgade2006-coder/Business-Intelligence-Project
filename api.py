import os
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

MODEL_PATH = os.getenv("MODEL_PATH", "model/model.joblib")
app = FastAPI(title="Predictive Maintenance API", version="1.0.0")
bundle = None

class SensorReading(BaseModel):
    temperature_c: float | None = None
    vibration_mm_s: float | None = None
    pressure_bar: float | None = None
    rpm: float | None = None
    current_a: float | None = None
    operating_hours: float | None = None

@app.on_event("startup")
def load_model():
    global bundle
    if not os.path.exists(MODEL_PATH):
        from train_model import train
        train()
    bundle = joblib.load(MODEL_PATH)

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": bundle is not None}

@app.post("/predict")
def predict(reading: SensorReading):
    if bundle is None:
        raise HTTPException(status_code=503, detail="Model is not loaded")
    features = bundle["features"]
    row = pd.DataFrame([[getattr(reading, f) for f in features]], columns=features)
    probability = float(bundle["model"].predict_proba(row)[0, 1])
    threshold = float(os.getenv("ALERT_THRESHOLD", "0.70"))
    return {
        "failure_probability_24h": round(probability, 4),
        "threshold": threshold,
        "alert": probability >= threshold,
        "prediction": "HIGH RISK" if probability >= threshold else "NORMAL"
    }
