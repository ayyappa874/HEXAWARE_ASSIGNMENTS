"""OrderItem REST routes using atomic SERIALIZABLE SQL transactions via shared DAOs."""

from fastapi import APIRouter, Depends

from app.dependencies import get_inventory_dao, get_order_dao, get_order_item_dao, get_sql_manager
from app.models.order_item import OrderItemCreate, OrderItemUpdate
from dao import InventoryDAO, OrderDAO, OrderItemDAO
from entity.order import OrderItem
from exception.domain_exceptions import (
    BusinessRuleException,
    InsufficientInventoryException,
    NotFoundException,
)
from util.db_connection import SQLServerConnectionManager

router = APIRouter(prefix="/order-items", tags=["Order Items"])


@router.post("/add")
def add_order_item(
    item: OrderItemCreate,
    sql_manager: SQLServerConnectionManager = Depends(get_sql_manager),
    order_dao: OrderDAO = Depends(get_order_dao),
    item_dao: OrderItemDAO = Depends(get_order_item_dao),
    inv_dao: InventoryDAO = Depends(get_inventory_dao),
):
    with sql_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
        if order_dao.get_by_id(item.order_id, cursor=cur) is None:
            raise NotFoundException("Order ID not found")
        inv = inv_dao.get_by_batch_id(item.batch_id, cursor=cur, for_update=True)
        if inv is None:
            raise NotFoundException("Inventory not found for batch")
        if not inv_dao.reserve_stock(item.batch_id, item.quantity, cursor=cur):
            raise InsufficientInventoryException(item.batch_id, item.quantity, inv.available_quantity)

        created = item_dao.create(
            OrderItem(
                order_id=item.order_id,
                batch_id=item.batch_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
            ),
            cursor=cur,
        )
        order_dao.adjust_total(item.order_id, created.subtotal, cursor=cur)

    return {
        "message": "Order item added successfully",
        "item_id": created.item_id,
        "order_id": created.order_id,
        "batch_id": created.batch_id,
        "subtotal": round(created.subtotal, 2),
    }


@router.get("/")
def get_all_order_items(item_dao: OrderItemDAO = Depends(get_order_item_dao)):
    items = [it.to_dict() for it in item_dao.get_all()]
    return {"total_items": len(items), "items": items}


@router.get("/{item_id}")
def get_order_item_by_id(item_id: int, item_dao: OrderItemDAO = Depends(get_order_item_dao)):
    it = item_dao.get_by_id(item_id)
    if it is None:
        raise NotFoundException("Order item not found")
    return it.to_dict()


@router.put("/{item_id}")
def update_order_item(
    item_id: int,
    item: OrderItemUpdate,
    sql_manager: SQLServerConnectionManager = Depends(get_sql_manager),
    order_dao: OrderDAO = Depends(get_order_dao),
    item_dao: OrderItemDAO = Depends(get_order_item_dao),
    inv_dao: InventoryDAO = Depends(get_inventory_dao),
):
    with sql_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
        existing = item_dao.get_by_id(item_id, cursor=cur)
        if existing is None:
            raise NotFoundException("Order item not found")

        qty_diff = item.quantity - existing.quantity
        if qty_diff > 0:
            inv = inv_dao.get_by_batch_id(existing.batch_id, cursor=cur, for_update=True)
            if not inv_dao.reserve_stock(existing.batch_id, qty_diff, cursor=cur):
                raise InsufficientInventoryException(
                    existing.batch_id, qty_diff, inv.available_quantity if inv else 0.0
                )
        elif qty_diff < 0:
            if not inv_dao.release_stock(existing.batch_id, abs(qty_diff), cursor=cur):
                raise BusinessRuleException("Reserved inventory is insufficient")

        updated = item_dao.update(item_id, item.quantity, item.unit_price, cursor=cur)
        assert updated is not None
        delta_total = updated.subtotal - existing.subtotal
        if not order_dao.adjust_total(existing.order_id, delta_total, cursor=cur):
            raise NotFoundException("Order not found")

    return {
        "message": "Order item updated successfully",
        "item_id": item_id,
        "order_id": existing.order_id,
        "old_subtotal": round(existing.subtotal, 2),
        "new_subtotal": round(updated.subtotal, 2),
    }


@router.delete("/{item_id}")
def delete_order_item(
    item_id: int,
    sql_manager: SQLServerConnectionManager = Depends(get_sql_manager),
    order_dao: OrderDAO = Depends(get_order_dao),
    item_dao: OrderItemDAO = Depends(get_order_item_dao),
    inv_dao: InventoryDAO = Depends(get_inventory_dao),
):
    with sql_manager.transaction(isolation_level="SERIALIZABLE") as (_, cur):
        existing = item_dao.get_by_id(item_id, cursor=cur)
        if existing is None:
            raise NotFoundException("Order item not found")
        if not inv_dao.release_stock(existing.batch_id, existing.quantity, cursor=cur):
            raise BusinessRuleException("Unable to restore reserved inventory")
        item_dao.delete(item_id, cursor=cur)
        if not order_dao.adjust_total(existing.order_id, -existing.subtotal, cursor=cur):
            raise NotFoundException("Order not found")

    return {
        "message": "Order item deleted successfully",
        "item_id": item_id,
        "inventory_restored": existing.quantity,
        "amount_removed": round(existing.subtotal, 2),
    }
