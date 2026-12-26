
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    customer_message: str = Field(min_length=1)
    ndr_reason: str = "Delivery issue"


class ChatResponse(BaseModel):
    conversation_id: int
    response: dict
