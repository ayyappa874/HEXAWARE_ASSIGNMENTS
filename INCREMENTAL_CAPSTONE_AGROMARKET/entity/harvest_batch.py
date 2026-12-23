"""HarvestBatch domain entity."""

from datetime import date
from typing import Any, Dict, Optional

from util.constants import BATCH_AVAILABLE
from util.validators import (
    validate_humidity,
    validate_non_empty_string,
    validate_positive_float,
    validate_positive_int,
    validate_quality_score,
)


class HarvestBatch:
    """Represents a harvested batch of produce with storage and quality telemetry."""

    def __init__(
        self,
        produce_id: int,
        harvest_date: date,
        quantity: float,
        storage_temperature: Optional[float] = None,
        expected_expiry_date: Optional[date] = None,
        batch_status: str = BATCH_AVAILABLE,
        humidity: Optional[float] = None,
        initial_quality: Optional[float] = None,
        batch_id: Optional[int] = None,
        produce_name: Optional[str] = None,
    ) -> None:
        self._batch_id = batch_id
        self.produce_id = produce_id
        self._harvest_date = harvest_date
        self.quantity = quantity
        self._storage_temperature = float(storage_temperature) if storage_temperature is not None else None
        self._expected_expiry_date = expected_expiry_date
        self.batch_status = batch_status
        self.humidity = humidity
        self.initial_quality = initial_quality
        self._produce_name = produce_name

    @property
    def batch_id(self) -> Optional[int]:
        return self._batch_id

    @property
    def produce_id(self) -> int:
        return self._produce_id

    @produce_id.setter
    def produce_id(self, value: int) -> None:
        self._produce_id = validate_positive_int(value, "produce_id")

    @property
    def harvest_date(self) -> date:
        return self._harvest_date

    @property
    def quantity(self) -> float:
        return self._quantity

    @quantity.setter
    def quantity(self, value: float) -> None:
        self._quantity = validate_positive_float(value, "quantity")

    @property
    def storage_temperature(self) -> Optional[float]:
        return self._storage_temperature

    @property
    def expected_expiry_date(self) -> Optional[date]:
        return self._expected_expiry_date

    @property
    def batch_status(self) -> str:
        return self._batch_status

    @batch_status.setter
    def batch_status(self, value: str) -> None:
        self._batch_status = validate_non_empty_string(value or BATCH_AVAILABLE, "batch_status", max_length=30)

    @property
    def humidity(self) -> Optional[float]:
        return self._humidity

    @humidity.setter
    def humidity(self, value: Optional[float]) -> None:
        self._humidity = validate_humidity(value) if value is not None else None

    @property
    def initial_quality(self) -> Optional[float]:
        return self._initial_quality

    @initial_quality.setter
    def initial_quality(self, value: Optional[float]) -> None:
        self._initial_quality = validate_quality_score(value) if value is not None else None

    @property
    def produce_name(self) -> Optional[str]:
        return self._produce_name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "batch_id": self._batch_id,
            "produce_id": self._produce_id,
            "produce_name": self._produce_name,
            "harvest_date": self._harvest_date.isoformat() if self._harvest_date else None,
            "quantity": self._quantity,
            "storage_temperature": self._storage_temperature,
            "expected_expiry_date": self._expected_expiry_date.isoformat() if self._expected_expiry_date else None,
            "batch_status": self._batch_status,
            "humidity": self._humidity,
            "initial_quality": self._initial_quality,
        }
