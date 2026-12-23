
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class TraceabilityCreate(BaseModel):
    batch_id: int
    event_type: str = Field(min_length=2, max_length=100)
    event_description: Optional[str] = None
    event_timestamp: Optional[datetime] = None
    location: Optional[str] = None


class TraceabilityUpdate(BaseModel):
    event_type: str = Field(min_length=2, max_length=100)
    event_description: Optional[str] = None
    event_timestamp: Optional[datetime] = None
    location: Optional[str] = None

