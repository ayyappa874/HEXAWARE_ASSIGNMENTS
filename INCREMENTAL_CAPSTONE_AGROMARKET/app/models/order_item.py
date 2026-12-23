from pydantic import BaseModel, Field


class OrderItemCreate(BaseModel):
    order_id: int
    batch_id: int
    quantity: float = Field(gt=0)
    unit_price: float = Field(gt=0)


class OrderItemUpdate(BaseModel):
    quantity: float = Field(gt=0)
    unit_price: float = Field(gt=0)
