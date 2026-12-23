import pytest
from pydantic import ValidationError
from app.models.delivery import DeliveryCreate


def test_delivery_valid_data():
    delivery = DeliveryCreate(
        order_id=2,
        delivery_address="Chennai, Tamil Nadu",
        delivery_status="Pending",
        transport_cost=50
    )

    assert delivery.order_id == 2
    assert delivery.delivery_status == "Pending"


def test_delivery_invalid_address():
    with pytest.raises(ValidationError):
        DeliveryCreate(
            order_id=2,
            delivery_address="ABC",
            transport_cost=50
        )


def test_delivery_negative_transport_cost():
    with pytest.raises(ValidationError):
        DeliveryCreate(
            order_id=2,
            delivery_address="Chennai, Tamil Nadu",
            transport_cost=-50
        )
