"""Train & persist the 7-day Demand Forecasting & Dynamic Pricing ML model."""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

AI_DIR = Path(__file__).resolve().parent
DATASET_PATH = AI_DIR / "datasets" / "demand_dataset.csv"
MODELS_DIR = AI_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODELS_DIR / "demand_model.pkl"
MODEL_CARD_PATH = MODELS_DIR / "demand_model_card.json"


def train_demand_model():
    """Train GradientBoostingRegressor to forecast 7-day produce demand (kg)."""
    data = pd.read_csv(DATASET_PATH)
    feature_cols = [
        "produce_type",
        "month",
        "day_of_week",
        "unit_price",
        "base_price",
        "avg_freshness_score",
        "rainfall_mm",
    ]
    X = data[feature_cols]
    y = data["demand_7d_kg"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["produce_type"]),
            ("num", "passthrough", [c for c in feature_cols if c != "produce_type"]),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    X_tr = preprocessor.fit_transform(X_train)
    X_te = preprocessor.transform(X_test)

    model = GradientBoostingRegressor(n_estimators=200, learning_rate=0.06, max_depth=4, random_state=42)
    model.fit(X_tr, y_train)
    preds = np.clip(model.predict(X_te), 0.0, None)

    metrics = {
        "test_mae": round(float(mean_absolute_error(y_test, preds)), 3),
        "test_rmse": round(float(np.sqrt(mean_squared_error(y_test, preds))), 3),
        "test_r2": round(float(r2_score(y_test, preds)), 4),
    }

    joblib.dump({"model": model, "preprocessor": preprocessor}, MODEL_PATH)

    card = {
        "model_family": "demand_7d_forecast",
        "selected_model": "GradientBoostingRegressor",
        "version": "1.0.0",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_rows": len(data),
        "features": feature_cols,
        "target": "demand_7d_kg",
        "metrics": metrics,
    }
    MODEL_CARD_PATH.write_text(json.dumps(card, indent=2), encoding="utf-8")
    print(f"Demand Model Trained | Metrics: {metrics}")
    print(f"Saved -> {MODEL_PATH} & {MODEL_CARD_PATH}")
    return model, card


if __name__ == "__main__":
    train_demand_model()
