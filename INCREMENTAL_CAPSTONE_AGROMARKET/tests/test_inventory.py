import pytest
from pydantic import ValidationError
from app.models.inventory import InventoryCreate


def test_inventory_valid_data():
    inventory = InventoryCreate(
        batch_id=1,
        available_quantity=100,
        reserved_quantity=10
    )

    assert inventory.batch_id == 1
    assert inventory.available_quantity == 100


def test_inventory_negative_available_quantity():
    with pytest.raises(ValidationError):
        InventoryCreate(
            batch_id=1,
            available_quantity=-10,
            reserved_quantity=0
        )


def test_inventory_negative_reserved_quantity():
    with pytest.raises(ValidationError):
        InventoryCreate(
            batch_id=1,
            available_quantity=100,
            reserved_quantity=-5
        )
