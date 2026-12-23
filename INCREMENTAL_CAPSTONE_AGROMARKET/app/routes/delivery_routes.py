"""Delivery REST routes delegating to the shared DeliveryDAO and OrderDAO layers."""

from datetime import datetime

from fastapi import APIRouter, Depends

from app.dependencies import get_delivery_dao, get_order_dao
from app.models.delivery import DeliveryCreate, DeliveryUpdate
from dao import DeliveryDAO, OrderDAO
from entity.delivery import Delivery
from exception.domain_exceptions import NotFoundException

router = APIRouter(prefix="/deliveries", tags=["Deliveries"])


@router.post("/add")
def add_delivery(
    delivery: DeliveryCreate,
    dao: DeliveryDAO = Depends(get_delivery_dao),
    order_dao: OrderDAO = Depends(get_order_dao),
):
    if order_dao.get_by_id(delivery.order_id) is None:
        raise NotFoundException("Order ID not found")
    created = dao.create(
        Delivery(
            order_id=delivery.order_id,
            delivery_address=delivery.delivery_address,
            delivery_status=delivery.delivery_status or "Pending",
            transport_cost=delivery.transport_cost,
        )
    )
    return {
        "message": "Delivery created successfully",
        "delivery_id": created.delivery_id,
        "order_id": created.order_id,
        "delivery_status": created.delivery_status,
    }


@router.get("/")
def get_all_deliveries(dao: DeliveryDAO = Depends(get_delivery_dao)):
    deliveries = [d.to_dict() for d in dao.get_all()]
    return {"total_deliveries": len(deliveries), "deliveries": deliveries}


@router.get("/{delivery_id}")
def get_delivery_by_id(delivery_id: int, dao: DeliveryDAO = Depends(get_delivery_dao)):
    delivery = dao.get_by_id(delivery_id)
    if delivery is None:
        raise NotFoundException("Delivery not found")
    return delivery.to_dict()


@router.put("/{delivery_id}")
def update_delivery(
    delivery_id: int, delivery: DeliveryUpdate, dao: DeliveryDAO = Depends(get_delivery_dao)
):
    existing = dao.get_by_id(delivery_id)
    if existing is None:
        raise NotFoundException("Delivery not found")
    dispatch_dt = (
        datetime.fromisoformat(delivery.dispatch_date)
        if delivery.dispatch_date
        else existing.dispatch_date
    )
    delivered_dt = (
        datetime.fromisoformat(delivery.delivered_date)
        if delivery.delivered_date
        else existing.delivered_date
    )
    dao.update(
        delivery_id,
        Delivery(
            order_id=existing.order_id,
            delivery_address=delivery.delivery_address,
            delivery_status=delivery.delivery_status or existing.delivery_status,
            dispatch_date=dispatch_dt,
            delivered_date=delivered_dt,
            transport_cost=delivery.transport_cost,
        ),
    )
    return {"message": "Delivery updated successfully", "delivery_id": delivery_id}


@router.delete("/{delivery_id}")
def delete_delivery(delivery_id: int, dao: DeliveryDAO = Depends(get_delivery_dao)):
    if not dao.delete(delivery_id):
        raise NotFoundException("Delivery not found")
    return {"message": "Delivery deleted successfully", "delivery_id": delivery_id}
