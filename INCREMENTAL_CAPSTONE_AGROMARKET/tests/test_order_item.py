import pytest
from pydantic import ValidationError
from app.models.order_item import OrderItemCreate


def test_order_item_valid_data():
    item = OrderItemCreate(
        order_id=2,
        batch_id=1,
        quantity=5,
        unit_price=40
    )

    assert item.order_id == 2
    assert item.quantity == 5
    assert item.unit_price == 40


def test_order_item_zero_quantity():
    with pytest.raises(ValidationError):
        OrderItemCreate(
            order_id=2,
            batch_id=1,
            quantity=0,
            unit_price=40
        )


def test_order_item_negative_price():
    with pytest.raises(ValidationError):
        OrderItemCreate(
            order_id=2,
            batch_id=1,
            quantity=5,
            unit_price=-40
        )
