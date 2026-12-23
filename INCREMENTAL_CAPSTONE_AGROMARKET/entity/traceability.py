"""TraceabilityEvent and PriceRecommendation domain entities."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.validators import (
    validate_non_empty_string,
    validate_optional_string,
    validate_positive_float,
    validate_positive_int,
)


class TraceabilityEvent:
    """Represents a farm-to-fork supply chain event for a HarvestBatch."""

    def __init__(
        self,
        batch_id: int,
        event_type: str,
        event_description: Optional[str] = None,
        event_timestamp: Optional[datetime] = None,
        location: Optional[str] = None,
        trace_id: Optional[int] = None,
        produce_name: Optional[str] = None,
    ) -> None:
        self._trace_id = trace_id
        self.batch_id = batch_id
        self.event_type = event_type
        self.event_description = event_description
        self._event_timestamp = event_timestamp
        self.location = location
        self._produce_name = produce_name

    @property
    def trace_id(self) -> Optional[int]:
        return self._trace_id

    @property
    def batch_id(self) -> int:
        return self._batch_id

    @batch_id.setter
    def batch_id(self, value: int) -> None:
        self._batch_id = validate_positive_int(value, "batch_id")

    @property
    def event_type(self) -> str:
        return self._event_type

    @event_type.setter
    def event_type(self, value: str) -> None:
        self._event_type = validate_non_empty_string(value, "Event type", min_length=2, max_length=100)

    @property
    def event_description(self) -> Optional[str]:
        return self._event_description

    @event_description.setter
    def event_description(self, value: Optional[str]) -> None:
        self._event_description = validate_optional_string(value, "Event description", max_length=300)

    @property
    def event_timestamp(self) -> Optional[datetime]:
        return self._event_timestamp

    @property
    def location(self) -> Optional[str]:
        return self._location

    @location.setter
    def location(self, value: Optional[str]) -> None:
        self._location = validate_optional_string(value, "Location", max_length=200)

    @property
    def produce_name(self) -> Optional[str]:
        return self._produce_name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "trace_id": self._trace_id,
            "batch_id": self._batch_id,
            "produce_name": self._produce_name,
            "event_type": self._event_type,
            "event_description": self._event_description,
            "event_timestamp": self._event_timestamp.isoformat() if self._event_timestamp else None,
            "location": self._location,
        }


class PriceRecommendation:
    """Represents an AI/heuristic price recommendation for a Produce item."""

    def __init__(
        self,
        produce_id: int,
        recommended_price: float,
        model_version: Optional[str] = None,
        recommendation_reason: Optional[str] = None,
        recommendation_id: Optional[int] = None,
        prediction_date: Optional[datetime] = None,
        produce_name: Optional[str] = None,
    ) -> None:
        self._recommendation_id = recommendation_id
        self.produce_id = produce_id
        self.recommended_price = recommended_price
        self.model_version = model_version
        self.recommendation_reason = recommendation_reason
        self._prediction_date = prediction_date
        self._produce_name = produce_name

    @property
    def recommendation_id(self) -> Optional[int]:
        return self._recommendation_id

    @property
    def produce_id(self) -> int:
        return self._produce_id

    @produce_id.setter
    def produce_id(self, value: int) -> None:
        self._produce_id = validate_positive_int(value, "produce_id")

    @property
    def recommended_price(self) -> float:
        return self._recommended_price

    @recommended_price.setter
    def recommended_price(self, value: float) -> None:
        self._recommended_price = validate_positive_float(value, "recommended_price")

    @property
    def model_version(self) -> Optional[str]:
        return self._model_version

    @model_version.setter
    def model_version(self, value: Optional[str]) -> None:
        self._model_version = validate_optional_string(value, "Model version", max_length=50)

    @property
    def recommendation_reason(self) -> Optional[str]:
        return self._recommendation_reason

    @recommendation_reason.setter
    def recommendation_reason(self, value: Optional[str]) -> None:
        self._recommendation_reason = validate_optional_string(value, "Recommendation reason", max_length=300)

    @property
    def prediction_date(self) -> Optional[datetime]:
        return self._prediction_date

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recommendation_id": self._recommendation_id,
            "produce_id": self._produce_id,
            "produce_name": self._produce_name,
            "recommended_price": round(self._recommended_price, 2),
            "model_version": self._model_version,
            "recommendation_reason": self._recommendation_reason,
            "prediction_date": self._prediction_date.isoformat() if self._prediction_date else None,
        }
