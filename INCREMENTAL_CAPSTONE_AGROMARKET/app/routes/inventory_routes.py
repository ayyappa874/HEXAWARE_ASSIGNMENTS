"""Inventory REST routes delegating to the shared InventoryDAO layer."""

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.dependencies import get_inventory_dao
from app.models.inventory import InventoryCreate
from dao import InventoryDAO
from entity.inventory import Inventory
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/inventory", tags=["Inventory"])


class InventoryUpdate(BaseModel):
    available_quantity: float = Field(ge=0)
    reserved_quantity: Optional[float] = Field(default=0, ge=0)


@router.post("/add")
def add_inventory(inventory: InventoryCreate, dao: InventoryDAO = Depends(get_inventory_dao)):
    created = dao.create(
        Inventory(
            batch_id=inventory.batch_id,
            available_quantity=inventory.available_quantity,
            reserved_quantity=inventory.reserved_quantity or 0.0,
        )
    )
    return {
        "message": "Inventory added successfully",
        "inventory_id": created.inventory_id,
        "batch_id": created.batch_id,
    }


@router.get("/")
def get_all_inventory(dao: InventoryDAO = Depends(get_inventory_dao)):
    records = [i.to_dict() for i in dao.get_all()]
    return {"total_inventory_records": len(records), "inventory": records}


@router.get("/{inventory_id}")
def get_inventory_by_id(inventory_id: int, dao: InventoryDAO = Depends(get_inventory_dao)):
    inv = dao.get_by_id(inventory_id)
    if inv is None:
        raise NotFoundException("Inventory record not found")
    return inv.to_dict()


@router.put("/{inventory_id}")
def update_inventory(
    inventory_id: int, inventory: InventoryUpdate, dao: InventoryDAO = Depends(get_inventory_dao)
):
    updated = dao.update(
        inventory_id,
        inventory.available_quantity,
        inventory.reserved_quantity or 0.0,
    )
    if updated is None:
        raise NotFoundException("Inventory record not found")
    return {"message": "Inventory updated successfully", "inventory_id": inventory_id}


@router.delete("/{inventory_id}")
def delete_inventory(inventory_id: int, dao: InventoryDAO = Depends(get_inventory_dao)):
    with dao._db_manager.transaction() as (_, cur):
        cur.execute("DELETE FROM dbo.Inventory WHERE inventory_id = ?", (inventory_id,))
        if cur.rowcount == 0:
            raise NotFoundException("Inventory record not found")
    return {"message": "Inventory deleted successfully", "inventory_id": inventory_id}
