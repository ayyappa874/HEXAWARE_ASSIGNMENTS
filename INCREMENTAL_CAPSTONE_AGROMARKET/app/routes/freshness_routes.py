
from fastapi import APIRouter, HTTPException

from app.models.freshness import FreshnessPredictionRequest

from app.ai.freshness_service import (
    predict_freshness,
    predict_batch_freshness
)

from app.ai.freshness_classifier import classify_freshness


router = APIRouter(
    prefix="/freshness",
    tags=["Freshness Prediction"]
)


# ==========================================
# PREDICT FRESHNESS USING MANUAL INPUT
# ==========================================

@router.post("/predict")
def predict_freshness_api(request: FreshnessPredictionRequest):

    try:
        prediction = predict_freshness(
            produce_type=request.produce_type,
            harvest_age_days=request.harvest_age_days,
            storage_temperature=request.storage_temperature,
            humidity=request.humidity,
            initial_quality=request.initial_quality
        )

        status = classify_freshness(prediction)

        return {
            "produce_type": request.produce_type,
            "predicted_remaining_shelf_life_days": float(prediction),
            "freshness_status": status,
            "unit": "days"
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


# ==========================================
# PREDICT FRESHNESS USING DATABASE BATCH ID
# ==========================================

@router.get("/predict-batch/{batch_id}")
def predict_batch_freshness_api(batch_id: int):

    try:
        result = predict_batch_freshness(batch_id)

        prediction = float(
            result["predicted_remaining_shelf_life_days"]
        )

        status = classify_freshness(prediction)

        result["predicted_remaining_shelf_life_days"] = prediction
        result["freshness_status"] = status

        # Convert other database values into JSON-compatible values
        for key, value in result.items():
            if hasattr(value, "item"):
                result[key] = value.item()
            elif hasattr(value, "__float__") and not isinstance(
                value, (str, int, float)
            ):
                result[key] = float(value)

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
