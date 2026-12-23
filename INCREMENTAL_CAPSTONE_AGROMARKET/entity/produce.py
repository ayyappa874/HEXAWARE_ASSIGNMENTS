"""Produce domain entity."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.validators import (
    validate_non_empty_string,
    validate_optional_string,
    validate_positive_int,
)


class Produce:
    """Represents a produce catalog item listed by a farmer."""

    def __init__(
        self,
        farmer_id: int,
        produce_name: str,
        unit: str,
        category: Optional[str] = None,
        description: Optional[str] = None,
        produce_id: Optional[int] = None,
        farmer_name: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ) -> None:
        self._produce_id = produce_id
        self.farmer_id = farmer_id
        self.produce_name = produce_name
        self.category = category
        self.unit = unit
        self.description = description
        self._farmer_name = farmer_name
        self._created_at = created_at

    @property
    def produce_id(self) -> Optional[int]:
        return self._produce_id

    @property
    def farmer_id(self) -> int:
        return self._farmer_id

    @farmer_id.setter
    def farmer_id(self, value: int) -> None:
        self._farmer_id = validate_positive_int(value, "farmer_id")

    @property
    def produce_name(self) -> str:
        return self._produce_name

    @produce_name.setter
    def produce_name(self, value: str) -> None:
        self._produce_name = validate_non_empty_string(value, "Produce name", min_length=2, max_length=100)

    @property
    def category(self) -> Optional[str]:
        return self._category

    @category.setter
    def category(self, value: Optional[str]) -> None:
        self._category = validate_optional_string(value, "Category", max_length=50)

    @property
    def unit(self) -> str:
        return self._unit

    @unit.setter
    def unit(self, value: str) -> None:
        self._unit = validate_non_empty_string(value, "Unit", min_length=1, max_length=20)

    @property
    def description(self) -> Optional[str]:
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._description = validate_optional_string(value, "Description", max_length=300)

    @property
    def farmer_name(self) -> Optional[str]:
        return self._farmer_name

    @property
    def created_at(self) -> Optional[datetime]:
        return self._created_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "produce_id": self._produce_id,
            "farmer_id": self._farmer_id,
            "farmer_name": self._farmer_name,
            "produce_name": self._produce_name,
            "category": self._category,
            "unit": self._unit,
            "description": self._description,
            "created_at": self._created_at.isoformat() if self._created_at else None,
        }
