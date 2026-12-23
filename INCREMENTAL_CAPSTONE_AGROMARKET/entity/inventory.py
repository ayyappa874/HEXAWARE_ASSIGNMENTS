"""Inventory domain entity."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.validators import validate_non_negative_float, validate_positive_int


class Inventory:
    """Tracks available and reserved stock quantities for a HarvestBatch."""

    def __init__(
        self,
        batch_id: int,
        available_quantity: float,
        reserved_quantity: float = 0.0,
        inventory_id: Optional[int] = None,
        produce_id: Optional[int] = None,
        produce_name: Optional[str] = None,
        last_updated: Optional[datetime] = None,
    ) -> None:
        self._inventory_id = inventory_id
        self.batch_id = batch_id
        self.available_quantity = available_quantity
        self.reserved_quantity = reserved_quantity
        self._produce_id = produce_id
        self._produce_name = produce_name
        self._last_updated = last_updated

    @property
    def inventory_id(self) -> Optional[int]:
        return self._inventory_id

    @property
    def batch_id(self) -> int:
        return self._batch_id

    @batch_id.setter
    def batch_id(self, value: int) -> None:
        self._batch_id = validate_positive_int(value, "batch_id")

    @property
    def available_quantity(self) -> float:
        return self._available_quantity

    @available_quantity.setter
    def available_quantity(self, value: float) -> None:
        self._available_quantity = validate_non_negative_float(value, "available_quantity")

    @property
    def reserved_quantity(self) -> float:
        return self._reserved_quantity

    @reserved_quantity.setter
    def reserved_quantity(self, value: float) -> None:
        self._reserved_quantity = validate_non_negative_float(value, "reserved_quantity")

    @property
    def total_quantity(self) -> float:
        return round(self._available_quantity + self._reserved_quantity, 2)

    @property
    def last_updated(self) -> Optional[datetime]:
        return self._last_updated

    def to_dict(self) -> Dict[str, Any]:
        return {
            "inventory_id": self._inventory_id,
            "batch_id": self._batch_id,
            "produce_id": self._produce_id,
            "produce_name": self._produce_name,
            "available_quantity": self._available_quantity,
            "reserved_quantity": self._reserved_quantity,
            "total_quantity": self.total_quantity,
            "last_updated": self._last_updated.isoformat() if self._last_updated else None,
        }
