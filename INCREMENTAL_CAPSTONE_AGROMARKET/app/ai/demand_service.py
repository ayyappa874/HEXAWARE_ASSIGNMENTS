"""Demand forecasting and spoilage-aware dynamic pricing optimizer."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import pandas as pd

AI_DIR = Path(__file__).resolve().parent
MODEL_PATH = AI_DIR / "models" / "demand_model.pkl"
MODEL_CARD_PATH = AI_DIR / "models" / "demand_model_card.json"

_CACHE: Dict[str, Any] = {}


def _load_bundle() -> Dict[str, Any]:
    if "bundle" not in _CACHE:
        _CACHE["bundle"] = joblib.load(MODEL_PATH)
    return _CACHE["bundle"]


def is_demand_model_loaded() -> bool:
    try:
        b = _load_bundle()
        return "model" in b and "preprocessor" in b
    except Exception:
        return False


def get_demand_model_card() -> Optional[Dict[str, Any]]:
    if not MODEL_CARD_PATH.exists():
        return None
    return json.loads(MODEL_CARD_PATH.read_text(encoding="utf-8"))


def predict_7d_demand(
    produce_type: str,
    unit_price: float,
    base_price: float,
    avg_freshness_score: float = 8.0,
    rainfall_mm: float = 4.0,
    month: Optional[int] = None,
    day_of_week: Optional[int] = None,
) -> float:
    """Forecast 7-day demand in kg for a given produce item and candidate price."""
    bundle = _load_bundle()
    now = datetime.now()
    row = pd.DataFrame([{
        "produce_type": produce_type,
        "month": month if month is not None else now.month,
        "day_of_week": day_of_week if day_of_week is not None else now.weekday(),
        "unit_price": float(unit_price),
        "base_price": float(base_price),
        "avg_freshness_score": float(avg_freshness_score),
        "rainfall_mm": float(rainfall_mm),
    }])
    X = bundle["preprocessor"].transform(row)
    return round(max(0.0, float(bundle["model"].predict(X)[0])), 2)


def optimize_dynamic_price(
    produce_type: str,
    base_price: float,
    remaining_shelf_life_days: float,
    available_stock_kg: float = 100.0,
) -> Dict[str, Any]:
    """Grid-search candidate prices balancing freshness urgency, demand elasticity, and revenue."""
    freshness_score = min(10.0, max(1.0, remaining_shelf_life_days))
    if remaining_shelf_life_days <= 2.0:
        candidates = [0.70, 0.75, 0.80, 0.85]
        urgency = "CLEARANCE"
    elif remaining_shelf_life_days <= 5.0:
        candidates = [0.85, 0.90, 0.95, 1.00]
        urgency = "ACCELERATE"
    else:
        candidates = [0.95, 1.00, 1.05, 1.10, 1.15]
        urgency = "OPTIMAL"

    best = None
    for mult in candidates:
        price = round(base_price * mult, 2)
        est_demand = predict_7d_demand(
            produce_type=produce_type,
            unit_price=price,
            base_price=base_price,
            avg_freshness_score=freshness_score,
        )
        expected_sold = min(available_stock_kg, est_demand)
        expected_revenue = round(expected_sold * price, 2)
        if best is None or expected_revenue > best["expected_revenue"]:
            best = {
                "produce_type": produce_type,
                "base_price": round(base_price, 2),
                "recommended_price": price,
                "multiplier": mult,
                "urgency": urgency,
                "forecasted_7d_demand_kg": est_demand,
                "expected_revenue": expected_revenue,
                "reason": (
                    f"{urgency} ({remaining_shelf_life_days:.1f}d left): ML forecasts "
                    f"{est_demand:.1f} kg 7d demand at ₹{price:.2f} (est. rev ₹{expected_revenue:.2f})"
                ),
            }
    assert best is not None
    return best
