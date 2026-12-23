import pytest
from pydantic import ValidationError
from app.routes.produce_routes import ProduceCreate


def test_produce_valid_data():
    produce = ProduceCreate(
        farmer_id=1,
        produce_name="Fresh Tomato",
        category="Vegetables",
        unit="kg",
        description="Fresh farm tomatoes"
    )

    assert produce.farmer_id == 1
    assert produce.produce_name == "Fresh Tomato"
    assert produce.unit == "kg"


def test_produce_invalid_name():
    with pytest.raises(ValidationError):
        ProduceCreate(
            farmer_id=1,
            produce_name="T",
            unit="kg"
        )


def test_produce_missing_unit():
    with pytest.raises(ValidationError):
        ProduceCreate(
            farmer_id=1,
            produce_name="Fresh Tomato"
        )
