from pydantic import BaseModel, Field
from typing import Optional


class InventoryCreate(BaseModel):
    batch_id: int
    available_quantity: float = Field(ge=0)
    reserved_quantity: Optional[float] = Field(default=0, ge=0)
