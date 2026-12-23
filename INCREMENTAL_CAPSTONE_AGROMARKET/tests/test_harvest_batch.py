import pytest
from pydantic import ValidationError
from datetime import date
from app.models.harvest_batch import HarvestBatchCreate


def test_harvest_batch_valid_data():
    batch = HarvestBatchCreate(
        produce_id=2,
        harvest_date=date(2026, 12, 9),
        quantity=100,
        storage_temperature=4.5,
        expected_expiry_date=date(2026, 12, 18),
        batch_status="Available"
    )

    assert batch.produce_id == 2
    assert batch.quantity == 100


def test_harvest_batch_zero_quantity():
    with pytest.raises(ValidationError):
        HarvestBatchCreate(
            produce_id=2,
            harvest_date=date(2026, 12, 9),
            quantity=0
        )


def test_harvest_batch_negative_quantity():
    with pytest.raises(ValidationError):
        HarvestBatchCreate(
            produce_id=2,
            harvest_date=date(2026, 12, 9),
            quantity=-10
        )
