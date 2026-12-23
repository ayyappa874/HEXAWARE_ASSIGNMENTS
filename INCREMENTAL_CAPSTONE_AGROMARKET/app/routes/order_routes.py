"""Order REST routes delegating to the shared OrderDAO layer."""

from fastapi import APIRouter, Depends

from app.dependencies import get_order_dao
from app.models.order import OrderCreate
from dao import OrderDAO
from entity.order import Order
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/create")
def create_order(order: OrderCreate, dao: OrderDAO = Depends(get_order_dao)):
    created = dao.create(
        Order(buyer_id=order.buyer_id, order_status=order.order_status or "Pending")
    )
    return {
        "message": "Order created successfully",
        "order_id": created.order_id,
        "buyer_id": created.buyer_id,
        "order_status": created.order_status,
    }


@router.get("/")
def get_all_orders(dao: OrderDAO = Depends(get_order_dao)):
    orders = [o.to_dict() for o in dao.get_all()]
    return {"total_orders": len(orders), "orders": orders}


@router.get("/{order_id}")
def get_order_by_id(order_id: int, dao: OrderDAO = Depends(get_order_dao)):
    order = dao.get_by_id(order_id)
    if order is None:
        raise NotFoundException("Order not found")
    return order.to_dict()
