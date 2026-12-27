
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Shipment, Conversation
from app.schemas.eval import (
    EvalConversationRequest,
    EvalMessageRequest
)
from app.integrations.tms_client import TMSClient
from app.services.eval_sessions import eval_sessions
from app.schemas.chat import ChatRequest
from app.routes.chat import chat_with_agent

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation API"]
)


@router.post("/conversations")
def start_eval_conversation(
    request: EvalConversationRequest,
    db: Session = Depends(get_db)
):
    # Fetch shipment from TMS.
    try:
        tms_client = TMSClient(api_key=request.tms_api_key)
        response = tms_client.get_shipment(request.awb)
        shipment_data = response.json()

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to fetch shipment from TMS."
        )

    if not isinstance(shipment_data, dict):
        raise HTTPException(
            status_code=502,
            detail="Invalid shipment response from TMS."
        )

    shipment_data = shipment_data.get("data", shipment_data)

    if not isinstance(shipment_data, dict):
        raise HTTPException(
            status_code=502,
            detail="Invalid shipment data."
        )

    awb = shipment_data.get("awb")

    if not awb or awb != request.awb:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found."
        )

    # Fetch matching open NDR event.
    try:
        ndr_records = tms_client.get_all_pages(
            "/v1/ndr",
            params={
                "status": "open",
                "per_page": 50
            }
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to fetch NDR records from TMS."
        )

    ndr = next(
        (
            record for record in ndr_records
            if record.get("awb") == request.awb
        ),
        None
    )

    if not ndr:
        raise HTTPException(
            status_code=404,
            detail="No open NDR found for this shipment."
        )

    customer = ndr.get("customer") or {}
    ndr_reason = ndr.get("reason_code", "Delivery issue")
    courier_remark = ndr.get("courier_remark", "")

    address = shipment_data.get("address") or {}

    # Find or create local shipment.
    shipment = db.query(Shipment).filter(
        Shipment.awb == awb
    ).first()

    if not shipment:
        shipment = Shipment(
            awb=awb,
            status=shipment_data.get("status", "ndr_open"),
            customer_name=customer.get("name"),
            customer_phone=customer.get("phone"),
            delivery_address=address.get("line1"),
            pincode=address.get("pincode")
        )

        db.add(shipment)
        db.commit()
        db.refresh(shipment)

    else:
        shipment.status = shipment_data.get(
            "status",
            shipment.status
        )
        shipment.delivery_address = address.get(
            "line1",
            shipment.delivery_address
        )
        shipment.pincode = address.get(
            "pincode",
            shipment.pincode
        )
        shipment.customer_name = customer.get(
            "name",
            shipment.customer_name
        )
        shipment.customer_phone = customer.get(
            "phone",
            shipment.customer_phone
        )

        db.commit()

    # Create evaluation conversation.
    conversation = Conversation(
        shipment_id=shipment.id,
        channel="evaluation",
        status="active"
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    # Store evaluation session details.
    eval_sessions[conversation.id] = {
        "api_key": request.tms_api_key,
        "ndr_reason": ndr_reason,
        "courier_remark": courier_remark,
        "language": customer.get("preferred_language")
    }

    return {
        "conversation_id": conversation.id,
        "messages": []
    }


@router.post("/conversations/{conversation_id}/messages")
def send_eval_message(
    conversation_id: int,
    request: EvalMessageRequest,
    db: Session = Depends(get_db)
):
    session = eval_sessions.get(conversation_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Evaluation conversation not found."
        )

    result = chat_with_agent(
        conversation_id=conversation_id,
        request=ChatRequest(
            customer_message=request.text,
            ndr_reason=(
                f"{session['ndr_reason']}. "
                f"Courier remark: {session['courier_remark']}"
            )
        ),
        db=db,
        tms_api_key=session["api_key"]
    )

    reply = result["response"]["reply"]

    return {
        "conversation_id": conversation_id,
        "messages": [
            {"text": reply}
        ]
    }
