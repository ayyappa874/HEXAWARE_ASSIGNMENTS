from pydantic import BaseModel, Field
from datetime import date
from typing import Optional


class HarvestBatchCreate(BaseModel):
    produce_id: int
    harvest_date: date
    quantity: float = Field(gt=0)
    storage_temperature: Optional[float] = None
    expected_expiry_date: Optional[date] = None
    batch_status: Optional[str] = "Available"
