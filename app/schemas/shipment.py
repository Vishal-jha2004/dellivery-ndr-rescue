from pydantic import BaseModel, ConfigDict
from typing import Optional


class ShipmentCreate(BaseModel):
    awb: str
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    delivery_address: Optional[str] = None
    pincode: Optional[str] = None
    status: str = "ndr_open"


class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    awb: str
    customer_name: Optional[str]
    customer_phone: Optional[str]
    delivery_address: Optional[str]
    pincode: Optional[str]
    status: str