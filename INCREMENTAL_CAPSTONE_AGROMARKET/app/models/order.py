from pydantic import BaseModel
from typing import Optional


class OrderCreate(BaseModel):
    buyer_id: int
    order_status: Optional[str] = "Pending"
