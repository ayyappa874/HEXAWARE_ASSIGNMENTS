import pytest
from pydantic import ValidationError
from app.models.order import OrderCreate


def test_order_valid_data():
    order = OrderCreate(
        buyer_id=1,
        order_status="Pending"
    )

    assert order.buyer_id == 1
    assert order.order_status == "Pending"


def test_order_missing_buyer_id():
    with pytest.raises(ValidationError):
        OrderCreate()


def test_order_default_status():
    order = OrderCreate(buyer_id=1)

    assert order.order_status == "Pending"
