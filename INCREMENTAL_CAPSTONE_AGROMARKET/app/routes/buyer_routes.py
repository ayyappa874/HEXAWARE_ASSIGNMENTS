"""Buyer REST routes delegating to the shared BuyerDAO layer."""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies import get_buyer_dao
from dao import BuyerDAO
from entity.buyer import Buyer
from exception.domain_exceptions import DuplicateRecordException, NotFoundException

router = APIRouter(prefix="/buyers", tags=["Buyers"])


class BuyerCreate(BaseModel):
    buyer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    email: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=300)


class BuyerUpdate(BaseModel):
    buyer_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)
    email: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=300)


@router.post("/register")
def register_buyer(buyer: BuyerCreate, dao: BuyerDAO = Depends(get_buyer_dao)):
    try:
        created = dao.create(
            Buyer(
                buyer_name=buyer.buyer_name,
                phone=buyer.phone,
                email=buyer.email,
                address=buyer.address,
            )
        )
    except DuplicateRecordException:
        raise DuplicateRecordException("Phone number already registered")

    return {
        "message": "Buyer registered successfully",
        "buyer_id": created.buyer_id,
        "buyer_name": created.buyer_name,
    }


@router.get("/")
def get_buyers(dao: BuyerDAO = Depends(get_buyer_dao)):
    buyers = [b.to_dict() for b in dao.get_all()]
    return {"total_buyers": len(buyers), "buyers": buyers}


@router.get("/{buyer_id}")
def get_buyer_by_id(buyer_id: int, dao: BuyerDAO = Depends(get_buyer_dao)):
    buyer = dao.get_by_id(buyer_id)
    if buyer is None:
        raise NotFoundException("Buyer not found")
    return buyer.to_dict()


@router.put("/{buyer_id}")
def update_buyer(buyer_id: int, buyer: BuyerUpdate, dao: BuyerDAO = Depends(get_buyer_dao)):
    try:
        updated = dao.update(
            buyer_id,
            Buyer(
                buyer_name=buyer.buyer_name,
                phone=buyer.phone,
                email=buyer.email,
                address=buyer.address,
            ),
        )
    except DuplicateRecordException:
        raise DuplicateRecordException("Phone number already registered")

    if updated is None:
        raise NotFoundException("Buyer not found")
    return {"message": "Buyer updated successfully", "buyer_id": buyer_id}


@router.delete("/{buyer_id}")
def delete_buyer(buyer_id: int, dao: BuyerDAO = Depends(get_buyer_dao)):
    if not dao.delete(buyer_id):
        raise NotFoundException("Buyer not found")
    return {"message": "Buyer deleted successfully", "buyer_id": buyer_id}
