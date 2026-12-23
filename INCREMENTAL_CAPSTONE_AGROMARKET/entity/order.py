"""Order and OrderItem domain entities."""

from datetime import datetime
from typing import Any, Dict, Optional

from util.constants import ORDER_PENDING
from util.validators import (
    validate_non_negative_float,
    validate_order_status,
    validate_positive_float,
    validate_positive_int,
)


class Order:
    """Represents a buyer order header in AgroMarketDB."""

    def __init__(
        self,
        buyer_id: int,
        order_status: str = ORDER_PENDING,
        total_amount: float = 0.0,
        order_id: Optional[int] = None,
        order_date: Optional[datetime] = None,
        buyer_name: Optional[str] = None,
    ) -> None:
        self._order_id = order_id
        self.buyer_id = buyer_id
        self._order_date = order_date
        self.total_amount = total_amount
        self.order_status = order_status
        self._buyer_name = buyer_name

    @property
    def order_id(self) -> Optional[int]:
        return self._order_id

    @property
    def buyer_id(self) -> int:
        return self._buyer_id

    @buyer_id.setter
    def buyer_id(self, value: int) -> None:
        self._buyer_id = validate_positive_int(value, "buyer_id")

    @property
    def order_date(self) -> Optional[datetime]:
        return self._order_date

    @property
    def total_amount(self) -> float:
        return self._total_amount

    @total_amount.setter
    def total_amount(self, value: float) -> None:
        self._total_amount = validate_non_negative_float(value, "total_amount")

    @property
    def order_status(self) -> str:
        return self._order_status

    @order_status.setter
    def order_status(self, value: str) -> None:
        self._order_status = validate_order_status(value or ORDER_PENDING)

    @property
    def buyer_name(self) -> Optional[str]:
        return self._buyer_name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self._order_id,
            "buyer_id": self._buyer_id,
            "buyer_name": self._buyer_name,
            "order_date": self._order_date.isoformat() if self._order_date else None,
            "total_amount": round(self._total_amount, 2),
            "order_status": self._order_status,
        }


class OrderItem:
    """Represents a line item inside a buyer Order."""

    def __init__(
        self,
        order_id: int,
        batch_id: int,
        quantity: float,
        unit_price: float,
        item_id: Optional[int] = None,
        subtotal: Optional[float] = None,
        produce_name: Optional[str] = None,
    ) -> None:
        self._item_id = item_id
        self.order_id = order_id
        self.batch_id = batch_id
        self.quantity = quantity
        self.unit_price = unit_price
        self._subtotal = float(subtotal) if subtotal is not None else round(self._quantity * self._unit_price, 2)
        self._produce_name = produce_name

    @property
    def item_id(self) -> Optional[int]:
        return self._item_id

    @property
    def order_id(self) -> int:
        return self._order_id

    @order_id.setter
    def order_id(self, value: int) -> None:
        self._order_id = validate_positive_int(value, "order_id")

    @property
    def batch_id(self) -> int:
        return self._batch_id

    @batch_id.setter
    def batch_id(self, value: int) -> None:
        self._batch_id = validate_positive_int(value, "batch_id")

    @property
    def quantity(self) -> float:
        return self._quantity

    @quantity.setter
    def quantity(self, value: float) -> None:
        self._quantity = validate_positive_float(value, "quantity")

    @property
    def unit_price(self) -> float:
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value: float) -> None:
        self._unit_price = validate_positive_float(value, "unit_price")

    @property
    def subtotal(self) -> float:
        return round(self._subtotal, 2)

    @property
    def produce_name(self) -> Optional[str]:
        return self._produce_name

    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_id": self._item_id,
            "order_id": self._order_id,
            "batch_id": self._batch_id,
            "produce_name": self._produce_name,
            "quantity": self._quantity,
            "unit_price": self._unit_price,
            "subtotal": self.subtotal,
        }
