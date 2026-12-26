
from pydantic import BaseModel, ConfigDict


class EventCreate(BaseModel):
    shipment_id: int
    event_type: str
    description: str


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shipment_id: int
    event_type: str
    description: str
    created_at: object
