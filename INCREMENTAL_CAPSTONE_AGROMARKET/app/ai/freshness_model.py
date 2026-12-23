"""Train & benchmark Freshness ML models and persist the winner + model card."""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score

from app.ai.preprocessing import load_and_prepare_data

AI_DIR = Path(__file__).resolve().parent
MODELS_DIR = AI_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODELS_DIR / "freshness_model.pkl"
MODEL_CARD_PATH = MODELS_DIR / "freshness_model_card.json"


def train_freshness_model():
    """Benchmark RandomForest vs GradientBoosting and persist best model + model card."""
    X_train, X_test, y_train, y_test, preprocessor, n_rows = load_and_prepare_data()

    candidates = {
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=200, max_depth=12, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=220, learning_rate=0.06, max_depth=5, random_state=42
        ),
    }

    benchmarks = {}
    best_name = None
    best_model = None
    best_rmse = float("inf")

    for name, est in candidates.items():
        cv_scores = cross_val_score(est, X_train, y_train, cv=5, scoring="neg_root_mean_squared_error")
        cv_rmse = float(-cv_scores.mean())
        est.fit(X_train, y_train)
        preds = np.clip(est.predict(X_test), 0.0, None)
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))
        benchmarks[name] = {
            "cv_rmse_5fold": round(cv_rmse, 4),
            "test_mae": round(mae, 4),
            "test_rmse": round(rmse, 4),
            "test_r2": round(r2, 4),
        }
        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name
            best_model = est

    assert best_model is not None and best_name is not None
    joblib.dump(
        {"model": best_model, "preprocessor": preprocessor, "model_name": best_name},
        MODEL_PATH,
    )

    model_card = {
        "model_family": "freshness_shelf_life",
        "selected_model": best_name,
        "version": "2.0.0",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_rows": n_rows,
        "features": [
            "produce_type",
            "harvest_age_days",
            "storage_temperature",
            "humidity",
            "initial_quality",
        ],
        "target": "remaining_shelf_life_days",
        "metrics": benchmarks[best_name],
        "benchmarks": benchmarks,
    }
    MODEL_CARD_PATH.write_text(json.dumps(model_card, indent=2), encoding="utf-8")

    print(f"Selected Freshness Model: {best_name} | Metrics: {benchmarks[best_name]}")
    print(f"Saved -> {MODEL_PATH} & {MODEL_CARD_PATH}")
    return best_model, model_card


if __name__ == "__main__":
    train_freshness_model()
