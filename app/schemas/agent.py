
from typing import Literal, Optional

from pydantic import BaseModel


class AgentResponse(BaseModel):
    intent: Literal[
        "reschedule",
        "address_correction",
        "landmark",
        "prepaid",
        "refusal",
        "abuse",
        "general",
        "opt_out",
        "unclear"
    ]

    reply: str

    suggested_action: Literal[
        "none",
        "reschedule",
        "update_address",
        "add_landmark",
        "switch_to_prepaid",
        "confirm_rto"
    ] = "none"

    delivery_slot: Optional[str] = None
    corrected_address: Optional[str] = None
    pincode: Optional[str] = None
    landmark: Optional[str] = None
    delivery_date: Optional[str] = None
    city: Optional[str] = None
    rto_reason: Optional[str] = None

    needs_customer_confirmation: bool = False
