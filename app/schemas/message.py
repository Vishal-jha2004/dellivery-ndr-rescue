from pydantic import BaseModel, ConfigDict


class MessageCreate(BaseModel):
    conversation_id: int
    sender: str
    content: str


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: str
    content: str