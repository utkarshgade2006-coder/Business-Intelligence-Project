import os
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split

FEATURES = ["temperature_c", "vibration_mm_s", "pressure_bar", "rpm", "current_a", "operating_hours"]

def make_history(n=12000, seed=42):
    rng = np.random.default_rng(seed)
    stress = rng.beta(1.8, 3.8, n)
    df = pd.DataFrame({
        "temperature_c": 55 + 48*stress + rng.normal(0, 3, n),
        "vibration_mm_s": 1.2 + 10*stress + rng.normal(0, .55, n),
        "pressure_bar": 8 - 2.2*stress + rng.normal(0, .22, n),
        "rpm": 1500 - 230*stress + rng.normal(0, 22, n),
        "current_a": 12 + 13*stress + rng.normal(0, .8, n),
        "operating_hours": rng.uniform(500, 12000, n)
    })
    # Synthetic label: high combined stress corresponds to a higher chance of failure in 24h.
    risk_score = (
        0.035*(df.temperature_c - 65).clip(lower=0)
        + 0.22*(df.vibration_mm_s - 3).clip(lower=0)
        + 0.55*(8 - df.pressure_bar).clip(lower=0)
        + 0.07*(df.current_a - 14).clip(lower=0)
        + 0.000025*(df.operating_hours - 6000).clip(lower=0)
    )
    probability = 1 / (1 + np.exp(-(risk_score - 2.0)))
    df["failure_24h"] = rng.binomial(1, probability)
    # Inject a small amount of missing historical data.
    for col in FEATURES:
        df.loc[rng.random(n) < .015, col] = np.nan
    return df

def train():
    os.makedirs("model", exist_ok=True)
    df = make_history()
    X, y = df[FEATURES], df["failure_24h"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=.2, random_state=42, stratify=y
    )
    model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=180, max_depth=12, min_samples_leaf=3,
            class_weight="balanced", random_state=42, n_jobs=-1
        ))
    ])
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    proba = model.predict_proba(X_test)[:, 1]
    print(classification_report(y_test, pred, zero_division=0))
    try:
        print("ROC-AUC:", round(roc_auc_score(y_test, proba), 4))
    except ValueError:
        print("ROC-AUC unavailable: only one class in test data.")
    joblib.dump({"model": model, "features": FEATURES}, "model/model.joblib")
    print("Saved model/model.joblib")

if __name__ == "__main__":
    train()
