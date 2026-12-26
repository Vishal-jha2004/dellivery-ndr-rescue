from pydantic import BaseModel, ConfigDict


class ConversationCreate(BaseModel):
    shipment_id: int
    channel: str = "web_chat"


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shipment_id: int
    status: str
    channel: str