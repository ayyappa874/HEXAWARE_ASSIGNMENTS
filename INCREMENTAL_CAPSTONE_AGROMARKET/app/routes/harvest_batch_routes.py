"""Harvest batch REST routes delegating to the shared HarvestBatchDAO layer."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies import get_batch_dao
from app.models.harvest_batch import HarvestBatchCreate
from dao import HarvestBatchDAO
from entity.harvest_batch import HarvestBatch
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/harvest-batches", tags=["Harvest Batches"])


class HarvestBatchUpdate(BaseModel):
    harvest_date: date
    quantity: float = Field(gt=0)
    storage_temperature: Optional[float] = None
    expected_expiry_date: Optional[date] = None
    batch_status: Optional[str] = "Available"


@router.post("/add")
def add_harvest_batch(batch: HarvestBatchCreate, dao: HarvestBatchDAO = Depends(get_batch_dao)):
    created = dao.create(
        HarvestBatch(
            produce_id=batch.produce_id,
            harvest_date=batch.harvest_date,
            quantity=batch.quantity,
            storage_temperature=batch.storage_temperature,
            expected_expiry_date=batch.expected_expiry_date,
            batch_status=batch.batch_status or "Available",
        )
    )
    return {
        "message": "Harvest batch added successfully",
        "batch_id": created.batch_id,
        "produce_id": created.produce_id,
    }


@router.get("/")
def get_all_harvest_batches(dao: HarvestBatchDAO = Depends(get_batch_dao)):
    batches = [b.to_dict() for b in dao.get_all()]
    return {"total_batches": len(batches), "batches": batches}


@router.get("/{batch_id}")
def get_harvest_batch_by_id(batch_id: int, dao: HarvestBatchDAO = Depends(get_batch_dao)):
    batch = dao.get_by_id(batch_id)
    if batch is None:
        raise NotFoundException("Harvest batch not found")
    return batch.to_dict()


@router.put("/{batch_id}")
def update_harvest_batch(
    batch_id: int, batch: HarvestBatchUpdate, dao: HarvestBatchDAO = Depends(get_batch_dao)
):
    existing = dao.get_by_id(batch_id)
    if existing is None:
        raise NotFoundException("Harvest batch not found")
    dao.update(
        batch_id,
        HarvestBatch(
            produce_id=existing.produce_id,
            harvest_date=batch.harvest_date,
            quantity=batch.quantity,
            storage_temperature=batch.storage_temperature,
            expected_expiry_date=batch.expected_expiry_date,
            batch_status=batch.batch_status or "Available",
            humidity=existing.humidity,
            initial_quality=existing.initial_quality,
        ),
    )
    return {"message": "Harvest batch updated successfully", "batch_id": batch_id}


@router.delete("/{batch_id}")
def delete_harvest_batch(batch_id: int, dao: HarvestBatchDAO = Depends(get_batch_dao)):
    if not dao.delete(batch_id):
        raise NotFoundException("Harvest batch not found")
    return {"message": "Harvest batch deleted successfully", "batch_id": batch_id}
