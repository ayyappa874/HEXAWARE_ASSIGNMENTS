
from pydantic import BaseModel, Field


class FreshnessPredictionRequest(BaseModel):

    produce_type: str = Field(min_length=2, max_length=50)

    harvest_age_days: int = Field(ge=0)

    storage_temperature: float

    humidity: float = Field(ge=0, le=100)

    initial_quality: float = Field(ge=0, le=10)
