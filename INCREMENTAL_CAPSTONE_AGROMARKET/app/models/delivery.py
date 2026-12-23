from pydantic import BaseModel, Field
from typing import Optional


class DeliveryCreate(BaseModel):
    order_id: int
    delivery_address: str = Field(min_length=5, max_length=300)
    delivery_status: Optional[str] = "Pending"
    transport_cost: Optional[float] = Field(default=None, ge=0)


class DeliveryUpdate(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=300)
    delivery_status: Optional[str] = None
    dispatch_date: Optional[str] = None
    delivered_date: Optional[str] = None
    transport_cost: Optional[float] = Field(default=None, ge=0)
