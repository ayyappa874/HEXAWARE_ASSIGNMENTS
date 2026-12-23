"""Farmer REST routes delegating to the shared FarmerDAO layer."""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies import get_farmer_dao
from dao import FarmerDAO
from entity.farmer import Farmer
from exception.domain_exceptions import DuplicateRecordException, NotFoundException

router = APIRouter(prefix="/farmers", tags=["Farmers"])


class FarmerCreate(BaseModel):
    farmer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    email: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=300)


class FarmerUpdate(BaseModel):
    farmer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    email: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=300)


@router.post("/register")
def register_farmer(farmer: FarmerCreate, dao: FarmerDAO = Depends(get_farmer_dao)):
    try:
        created = dao.create(
            Farmer(
                farmer_name=farmer.farmer_name,
                phone=farmer.phone,
                email=farmer.email,
                address=farmer.address,
            )
        )
    except DuplicateRecordException:
        raise DuplicateRecordException("Phone number already registered")

    return {
        "message": "Farmer registered successfully",
        "farmer_id": created.farmer_id,
        "farmer_name": created.farmer_name,
    }


@router.get("/")
def get_farmers(dao: FarmerDAO = Depends(get_farmer_dao)):
    farmers = [f.to_dict() for f in dao.get_all()]
    return {"total_farmers": len(farmers), "farmers": farmers}


@router.get("/{farmer_id}")
def get_farmer_by_id(farmer_id: int, dao: FarmerDAO = Depends(get_farmer_dao)):
    farmer = dao.get_by_id(farmer_id)
    if farmer is None:
        raise NotFoundException("Farmer not found")
    return farmer.to_dict()


@router.put("/{farmer_id}")
def update_farmer(farmer_id: int, farmer: FarmerUpdate, dao: FarmerDAO = Depends(get_farmer_dao)):
    try:
        updated = dao.update(
            farmer_id,
            Farmer(
                farmer_name=farmer.farmer_name,
                phone=farmer.phone,
                email=farmer.email,
                address=farmer.address,
            ),
        )
    except DuplicateRecordException:
        raise DuplicateRecordException("Phone number already registered")

    if updated is None:
        raise NotFoundException("Farmer not found")
    return {"message": "Farmer updated successfully", "farmer_id": farmer_id}


@router.delete("/{farmer_id}")
def delete_farmer(farmer_id: int, dao: FarmerDAO = Depends(get_farmer_dao)):
    if not dao.delete(farmer_id):
        raise NotFoundException("Farmer not found")
    return {"message": "Farmer deleted successfully", "farmer_id": farmer_id}
