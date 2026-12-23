import pytest
from pydantic import ValidationError
from app.routes.buyer_routes import BuyerCreate


def test_buyer_valid_data():
    buyer = BuyerCreate(
        buyer_name="Priya Sharma",
        phone="9000000003",
        email="priya@example.com",
        address="Chennai, Tamil Nadu"
    )

    assert buyer.buyer_name == "Priya Sharma"
    assert buyer.phone == "9000000003"


def test_buyer_invalid_name():
    with pytest.raises(ValidationError):
        BuyerCreate(
            buyer_name="P",
            phone="9000000003"
        )


def test_buyer_invalid_phone():
    with pytest.raises(ValidationError):
        BuyerCreate(
            buyer_name="Priya Sharma",
            phone="12345"
        )


def test_buyer_optional_fields():
    buyer = BuyerCreate(
        buyer_name="Priya Sharma",
        phone="9000000003"
    )

    assert buyer.email is None
    assert buyer.address is None
