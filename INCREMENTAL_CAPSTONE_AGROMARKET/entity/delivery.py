"""Delivery domain entity."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.constants import DELIVERY_PENDING
from util.validators import (
    validate_delivery_status,
    validate_non_empty_string,
    validate_non_negative_float,
    validate_positive_int,
)


class Delivery:
    """Represents logistics and shipment tracking for an Order."""

    def __init__(
        self,
        order_id: int,
        delivery_address: str,
        delivery_status: str = DELIVERY_PENDING,
        dispatch_date: Optional[datetime] = None,
        delivered_date: Optional[datetime] = None,
        transport_cost: Optional[float] = None,
        delivery_id: Optional[int] = None,
    ) -> None:
        self._delivery_id = delivery_id
        self.order_id = order_id
        self.delivery_address = delivery_address
        self.delivery_status = delivery_status
        self._dispatch_date = dispatch_date
        self._delivered_date = delivered_date
        self.transport_cost = transport_cost

    @property
    def delivery_id(self) -> Optional[int]:
        return self._delivery_id

    @property
    def order_id(self) -> int:
        return self._order_id

    @order_id.setter
    def order_id(self, value: int) -> None:
        self._order_id = validate_positive_int(value, "order_id")

    @property
    def delivery_address(self) -> str:
        return self._delivery_address

    @delivery_address.setter
    def delivery_address(self, value: str) -> None:
        self._delivery_address = validate_non_empty_string(
            value, "Delivery address", min_length=5, max_length=300
        )

    @property
    def delivery_status(self) -> str:
        return self._delivery_status

    @delivery_status.setter
    def delivery_status(self, value: str) -> None:
        self._delivery_status = validate_delivery_status(value or DELIVERY_PENDING)

    @property
    def dispatch_date(self) -> Optional[datetime]:
        return self._dispatch_date

    @property
    def delivered_date(self) -> Optional[datetime]:
        return self._delivered_date

    @property
    def transport_cost(self) -> Optional[float]:
        return self._transport_cost

    @transport_cost.setter
    def transport_cost(self, value: Optional[float]) -> None:
        self._transport_cost = (
            validate_non_negative_float(value, "transport_cost")
            if value is not None
            else None
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "delivery_id": self._delivery_id,
            "order_id": self._order_id,
            "delivery_address": self._delivery_address,
            "delivery_status": self._delivery_status,
            "dispatch_date": self._dispatch_date.isoformat() if self._dispatch_date else None,
            "delivered_date": self._delivered_date.isoformat() if self._delivered_date else None,
            "transport_cost": self._transport_cost,
        }
