from pydantic import BaseModel, Field


class EvalConversationRequest(BaseModel):
    awb: str = Field(min_length=1)
    tms_api_key: str = Field(min_length=1)


class EvalMessageRequest(BaseModel):
    text: str = Field(min_length=1)