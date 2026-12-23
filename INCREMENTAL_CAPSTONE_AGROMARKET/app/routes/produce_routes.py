"""Produce REST routes delegating to the shared ProduceDAO layer."""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies import get_produce_dao
from dao import ProduceDAO
from entity.produce import Produce
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/produce", tags=["Produce"])


class ProduceCreate(BaseModel):
    farmer_id: int
    produce_name: str = Field(min_length=2, max_length=100)
    category: Optional[str] = None
    unit: str = Field(min_length=1, max_length=20)
    description: Optional[str] = Field(default=None, max_length=300)


class ProduceUpdate(BaseModel):
    produce_name: str = Field(min_length=2, max_length=100)
    category: Optional[str] = None
    unit: str = Field(min_length=1, max_length=20)
    description: Optional[str] = Field(default=None, max_length=300)


@router.post("/add")
def add_produce(produce: ProduceCreate, dao: ProduceDAO = Depends(get_produce_dao)):
    created = dao.create(
        Produce(
            farmer_id=produce.farmer_id,
            produce_name=produce.produce_name,
            category=produce.category,
            unit=produce.unit,
            description=produce.description,
        )
    )
    return {
        "message": "Produce added successfully",
        "produce_id": created.produce_id,
        "produce_name": created.produce_name,
    }


@router.get("/")
def get_all_produce(dao: ProduceDAO = Depends(get_produce_dao)):
    products = [p.to_dict() for p in dao.get_all()]
    return {"total_products": len(products), "products": products}


@router.get("/{produce_id}")
def get_produce_by_id(produce_id: int, dao: ProduceDAO = Depends(get_produce_dao)):
    produce = dao.get_by_id(produce_id)
    if produce is None:
        raise NotFoundException("Produce not found")
    return produce.to_dict()


@router.put("/{produce_id}")
def update_produce(produce_id: int, produce: ProduceUpdate, dao: ProduceDAO = Depends(get_produce_dao)):
    existing = dao.get_by_id(produce_id)
    if existing is None:
        raise NotFoundException("Produce not found")
    dao.update(
        produce_id,
        Produce(
            farmer_id=existing.farmer_id,
            produce_name=produce.produce_name,
            category=produce.category,
            unit=produce.unit,
            description=produce.description,
        ),
    )
    return {"message": "Produce updated successfully", "produce_id": produce_id}


@router.delete("/{produce_id}")
def delete_produce(produce_id: int, dao: ProduceDAO = Depends(get_produce_dao)):
    if not dao.delete(produce_id):
        raise NotFoundException("Produce not found")
    return {"message": "Produce deleted successfully", "produce_id": produce_id}
