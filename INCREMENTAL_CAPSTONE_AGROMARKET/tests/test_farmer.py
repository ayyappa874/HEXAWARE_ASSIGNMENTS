import pytest
from pydantic import ValidationError
from app.routes.farmer_routes import FarmerCreate


def test_farmer_valid_data():
    farmer = FarmerCreate(
        farmer_name="Ravi Kumar",
        phone="9876543210",
        email="ravi@example.com",
        address="Rajahmundry"
    )

    assert farmer.farmer_name == "Ravi Kumar"
    assert farmer.phone == "9876543210"


def test_farmer_invalid_name():
    with pytest.raises(ValidationError):
        FarmerCreate(
            farmer_name="R",
            phone="9876543210"
        )


def test_farmer_invalid_phone():
    with pytest.raises(ValidationError):
        FarmerCreate(
            farmer_name="Ravi Kumar",
            phone="12345"
        )


def test_farmer_optional_fields():
    farmer = FarmerCreate(
        farmer_name="Ravi Kumar",
        phone="9876543210"
    )

    assert farmer.email is None
    assert farmer.address is None
