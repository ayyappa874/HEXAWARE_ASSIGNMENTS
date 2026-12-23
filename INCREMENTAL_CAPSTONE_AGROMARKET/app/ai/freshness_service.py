"""Freshness prediction service with path-safe model loading and model card metadata."""

import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import pandas as pd

from app.database.db import get_connection

AI_DIR = Path(__file__).resolve().parent
MODEL_PATH = AI_DIR / "models" / "freshness_model.pkl"
MODEL_CARD_PATH = AI_DIR / "models" / "freshness_model_card.json"

_CACHE: Dict[str, Any] = {}


def _load_bundle() -> Dict[str, Any]:
    if "bundle" not in _CACHE:
        _CACHE["bundle"] = joblib.load(MODEL_PATH)
    return _CACHE["bundle"]


def reload_model() -> None:
    """Clear in-memory model cache after retraining."""
    _CACHE.clear()


def is_model_loaded() -> bool:
    try:
        bundle = _load_bundle()
        return "model" in bundle and "preprocessor" in bundle
    except Exception:
        return False


def get_model_card() -> Optional[Dict[str, Any]]:
    if not MODEL_CARD_PATH.exists():
        return None
    return json.loads(MODEL_CARD_PATH.read_text(encoding="utf-8"))


def predict_freshness(
    produce_type: str,
    harvest_age_days: int,
    storage_temperature: float,
    humidity: float,
    initial_quality: float,
) -> float:
    """Predict remaining shelf life days using the trained freshness ML pipeline."""
    bundle = _load_bundle()
    model = bundle["model"]
    preprocessor = bundle["preprocessor"]

    input_data = pd.DataFrame([{
        "produce_type": produce_type,
        "harvest_age_days": harvest_age_days,
        "storage_temperature": storage_temperature,
        "humidity": humidity,
        "initial_quality": initial_quality,
    }])

    processed_data = preprocessor.transform(input_data)
    prediction = float(model.predict(processed_data)[0])
    return round(max(0.0, prediction), 2)


def _infer_produce_type(produce_name: str) -> str:
    lowered = produce_name.lower()
    for ptype in ("Tomato", "Potato", "Onion", "Apple", "Banana", "Carrot"):
        if ptype.lower() in lowered:
            return ptype
    raise ValueError("Unsupported produce type for freshness prediction")


def predict_batch_freshness(batch_id: int) -> Dict[str, Any]:
    """Predict remaining shelf life for a harvest batch stored in SQL Server."""
    connection = get_connection()
    if connection is None:
        raise RuntimeError("Database connection failed")

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT p.produce_name, hb.harvest_date, hb.storage_temperature,
                   hb.humidity, hb.initial_quality
            FROM HarvestBatch hb
            JOIN Produce p ON hb.produce_id = p.produce_id
            WHERE hb.batch_id = ?
            """,
            (batch_id,),
        )
        batch = cursor.fetchone()
        if batch is None:
            raise ValueError("Harvest batch not found")

        produce_name, harvest_date, storage_temp, humidity, initial_quality = batch
        produce_type = _infer_produce_type(produce_name)
        if harvest_date is None:
            raise ValueError("Harvest date is missing")
        harvest_age_days = (date.today() - harvest_date).days
        if harvest_age_days < 0:
            raise ValueError("Harvest date cannot be in the future")
        if storage_temp is None or humidity is None or initial_quality is None:
            raise ValueError("Batch storage telemetry (temperature, humidity, quality) is incomplete")

        prediction = predict_freshness(
            produce_type=produce_type,
            harvest_age_days=harvest_age_days,
            storage_temperature=float(storage_temp),
            humidity=float(humidity),
            initial_quality=float(initial_quality),
        )
        return {
            "batch_id": batch_id,
            "produce_type": produce_name,
            "harvest_age_days": harvest_age_days,
            "storage_temperature": float(storage_temp),
            "humidity": float(humidity),
            "initial_quality": float(initial_quality),
            "predicted_remaining_shelf_life_days": prediction,
            "unit": "days",
        }
    finally:
        connection.close()
