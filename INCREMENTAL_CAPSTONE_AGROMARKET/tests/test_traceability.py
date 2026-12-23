import pytest
from pydantic import ValidationError
from app.models.traceability import TraceabilityCreate


def test_traceability_valid_data():
    event = TraceabilityCreate(
        batch_id=1,
        event_type="Quality Check",
        event_description="Batch passed quality inspection",
        location="Rajahmundry, Andhra Pradesh"
    )

    assert event.batch_id == 1
    assert event.event_type == "Quality Check"


def test_traceability_invalid_event_type():
    with pytest.raises(ValidationError):
        TraceabilityCreate(
            batch_id=1,
            event_type="Q"
        )


def test_traceability_missing_batch_id():
    with pytest.raises(ValidationError):
        TraceabilityCreate(
            event_type="Quality Check"
        )
