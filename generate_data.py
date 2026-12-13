import json, os, time
from datetime import datetime, timezone
import numpy as np

METRICS = ["temperature_c", "vibration_mm_s", "pressure_bar", "rpm", "current_a", "operating_hours"]

def sample_sensor_row(rng=None):
    rng = rng or np.random.default_rng()
    stress = rng.beta(1.7, 4.0)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "machine_id": "MACHINE-001",
        "temperature_c": round(float(55 + 48*stress + rng.normal(0, 2.5)), 2),
        "vibration_mm_s": round(float(1.2 + 10*stress + rng.normal(0, .45)), 2),
        "pressure_bar": round(float(8.0 - 2.2*stress + rng.normal(0, .18)), 2),
        "rpm": round(float(1500 - 230*stress + rng.normal(0, 18)), 2),
        "current_a": round(float(12 + 13*stress + rng.normal(0, .7)), 2),
        "operating_hours": round(float(rng.uniform(500, 12000)), 1)
    }

def stream(path="data/telemetry.jsonl", interval=2):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng()
    while True:
        row = sample_sensor_row(rng)
        # Occasionally simulate a missing sensor reading.
        if rng.random() < .04:
            row[rng.choice(METRICS)] = None
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        time.sleep(interval)

if __name__ == "__main__":
    stream()
