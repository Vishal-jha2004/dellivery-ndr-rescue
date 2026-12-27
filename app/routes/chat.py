
import hashlib
import json
import traceback
import hashlib
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import (
    Conversation,
    Message,
    ShipmentEvent,
    TMSAction
)
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.agent import generate_agent_response
from app.integrations.tms_client import TMSClient

from app.services.writeback import (
    schedule_delivery_reattempt,
    update_customer_address,
    switch_customer_to_prepaid,
    confirm_return_to_origin,
    process_customer_opt_out
)


router = APIRouter(
    prefix="/conversations",
    tags=["AI Chat"]
)


def generate_idempotency_key(awb, action, payload):
    """Generate a stable key for the same shipment action and payload."""

    action_data = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False
    )

    unique_data = f"{awb}:{action}:{action_data}"

    return hashlib.sha256(
        unique_data.encode("utf-8")
    ).hexdigest()

def is_opt_out_message(message):
    """Detect explicit customer requests to stop messaging."""

    text = message.strip().casefold()

    if re.search(r"\bstop\b", text):
        return True

    opt_out_phrases = [
        "unsubscribe",
        "opt out",
        "opt-out",
        "do not contact me",
        "don't contact me",
        "do not message me",
        "don't message me",
        "stop messaging",
        "stop sending messages",
        "बंद करो",
        "मैसेज बंद करो",
        "मैसेज मत भेजो",
        "संदेश बंद करो",
        "संदेश मत भेजो",
        "நிறுத்து",
        "செய்தி அனுப்பாதே",
    ]

    return any(phrase in text for phrase in opt_out_phrases)

def execute_persistent_tms_action(
    db,
    shipment,
    action_type,
    idempotency_key,
    action_function
):
    """Persist TMS actions and reuse completed results."""

    existing_action = db.query(TMSAction).filter(
        TMSAction.idempotency_key == idempotency_key
    ).first()

    if existing_action and existing_action.status == "completed":
        return json.loads(existing_action.response), True

    if existing_action:
        action_record = existing_action
        action_record.status = "pending"
    else:
        action_record = TMSAction(
            shipment_id=shipment.id,
            action_type=action_type,
            idempotency_key=idempotency_key,
            status="pending"
        )
        db.add(action_record)

    db.commit()

    try:
        result = action_function()

        action_record.status = (
            "completed" if result.get("success") else "failed"
        )

        action_record.response = json.dumps(
            result,
            ensure_ascii=False
        )

        db.commit()

        return result, False

    except Exception:
        db.rollback()

        action_record = db.query(TMSAction).filter(
            TMSAction.idempotency_key == idempotency_key
        ).first()

        if action_record:
            action_record.status = "failed"
            db.commit()

        raise


@router.post(
    "/{conversation_id}/chat",
    response_model=ChatResponse
)
def chat_with_agent(
    conversation_id: int,
    request: ChatRequest,
    db: Session = Depends(get_db),
    tms_api_key: str = None
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    if conversation.status == "opted_out":
        raise HTTPException(
            status_code=403,
            detail="Customer has opted out of messaging"
        )

    if conversation.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Conversation is not active"
        )

    shipment = conversation.shipment

    if not shipment:
        raise HTTPException(
            status_code=404,
            detail="Shipment not found for this conversation"
        )

    # Fetch previous conversation messages
    conversation_history = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.id).all()

    history = []

    for message in conversation_history:
        history.append({
            "role": (
                "assistant"
                if message.sender == "assistant"
                else "user"
            ),
            "content": message.content
        })

    # Save customer message
    customer_message = Message(
        conversation_id=conversation_id,
        sender="customer",
        content=request.customer_message
    )

    db.add(customer_message)
    db.commit()

        # Handle opt-out before calling the AI service.
    if is_opt_out_message(request.customer_message):

        # Persist local opt-out immediately.
        conversation.status = "opted_out"
        db.commit()

        payload = {"action": "opt_out"}

        idempotency_key = generate_idempotency_key(
            shipment.awb,
            "opt_out",
            payload
        )

        tms_client = (
                TMSClient(api_key=tms_api_key)
                if tms_api_key
                else TMSClient()
            )

        try:
            writeback_result, replayed = execute_persistent_tms_action(
                db=db,
                shipment=shipment,
                action_type="opt_out",
                idempotency_key=idempotency_key,
                action_function=lambda: process_customer_opt_out(
                    tms_client=tms_client,
                    awb=shipment.awb,
                    idempotency_key=idempotency_key
                )
            )

        except Exception:
            writeback_result = {
                "success": False,
                "message": "Local opt-out applied. TMS update failed."
            }

        # Avoid duplicate timeline events.
        existing_event = db.query(ShipmentEvent).filter(
            ShipmentEvent.shipment_id == shipment.id,
            ShipmentEvent.event_type == "customer_opted_out"
        ).first()

        if not existing_event:
            db.add(ShipmentEvent(
                shipment_id=shipment.id,
                event_type="customer_opted_out",
                description=(
                    "Customer opted out of further delivery messages."
                    if writeback_result.get("success")
                    else "Customer opted out locally. TMS update failed."
                )
            ))

        reply = (
            "You have been unsubscribed from further delivery messages."
        )

        db.add(Message(
            conversation_id=conversation_id,
            sender="assistant",
            content=reply
        ))

        db.commit()

        return {
            "conversation_id": conversation_id,
            "response": {
                "intent": "opt_out",
                "reply": reply,
                "suggested_action": "none",
                "needs_customer_confirmation": False,
                "writeback": writeback_result
            }
        }

    # Generate AI response
    try:
        agent_response = generate_agent_response(
            customer_message=request.customer_message,
            ndr_reason=request.ndr_reason,
            conversation_history=history
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily unavailable. Please try again."
        ) from error

    response_data = agent_response.model_dump()

    writeback_result = {
        "success": False,
        "message": "No TMS action required."
    }

    action_was_replayed = False

    tms_client = (
            TMSClient(api_key=tms_api_key)
            if tms_api_key
            else TMSClient()
        )

    awb = shipment.awb

    customer_confirmed = (
        not agent_response.needs_customer_confirmation
    )

    action = agent_response.suggested_action

    # 1. Schedule delivery reattempt
    if action == "reschedule":

        payload = {
            "date": agent_response.delivery_date,
            "slot": agent_response.delivery_slot
        }

        idempotency_key = generate_idempotency_key(
            awb,
            action,
            payload
        )

        try:
            writeback_result, action_was_replayed = (
                execute_persistent_tms_action(
                    db=db,
                    shipment=shipment,
                    action_type=action,
                    idempotency_key=idempotency_key,
                    action_function=lambda: schedule_delivery_reattempt(
                        tms_client=tms_client,
                        awb=awb,
                        date=agent_response.delivery_date,
                        slot=agent_response.delivery_slot,
                        note=request.ndr_reason,
                        idempotency_key=idempotency_key,
                        customer_confirmed=customer_confirmed
                    )
                )
            )

        except Exception as error:
            print("RESCHEDULE ERROR:", repr(error))
            traceback.print_exc()

            writeback_result = {
                "success": False,
                "message": "Delivery rescheduling failed. Please try again."
            }

    # 2. Update customer address
    elif action == "update_address":

        payload = {
            "line1": agent_response.corrected_address,
            "landmark": agent_response.landmark,
            "city": agent_response.city,
            "pincode": agent_response.pincode
        }

        idempotency_key = generate_idempotency_key(
            awb,
            action,
            payload
        )

        try:
            writeback_result, action_was_replayed = (
                execute_persistent_tms_action(
                    db=db,
                    shipment=shipment,
                    action_type=action,
                    idempotency_key=idempotency_key,
                    action_function=lambda: update_customer_address(
                        tms_client=tms_client,
                        awb=awb,
                        line1=agent_response.corrected_address,
                        landmark=agent_response.landmark or "",
                        city=agent_response.city,
                        pincode=agent_response.pincode,
                        idempotency_key=idempotency_key,
                        customer_confirmed=customer_confirmed
                    )
                )
            )

        except Exception as error:
            print("ADDRESS UPDATE ERROR:", repr(error))
            traceback.print_exc()

            writeback_result = {
                "success": False,
                "message": "Address update failed. Please try again."
            }

    # 3. Switch COD to prepaid
    elif action == "switch_to_prepaid":

        payload = {
            "mode": "prepaid"
        }

        idempotency_key = generate_idempotency_key(
            awb,
            action,
            payload
        )

        try:
            writeback_result, action_was_replayed = (
                execute_persistent_tms_action(
                    db=db,
                    shipment=shipment,
                    action_type=action,
                    idempotency_key=idempotency_key,
                    action_function=lambda: switch_customer_to_prepaid(
                        tms_client=tms_client,
                        awb=awb,
                        idempotency_key=idempotency_key,
                        customer_confirmed=customer_confirmed
                    )
                )
            )

        except Exception as error:
            print("PREPAID UPDATE ERROR:", repr(error))
            traceback.print_exc()

            writeback_result = {
                "success": False,
                "message": "Prepaid conversion failed. Please try again."
            }

    # 4. Confirm return to origin
    elif action == "confirm_rto":

        payload = {
            "reason": agent_response.rto_reason
        }

        idempotency_key = generate_idempotency_key(
            awb,
            action,
            payload
        )

        try:
            writeback_result, action_was_replayed = (
                execute_persistent_tms_action(
                    db=db,
                    shipment=shipment,
                    action_type=action,
                    idempotency_key=idempotency_key,
                    action_function=lambda: confirm_return_to_origin(
                        tms_client=tms_client,
                        awb=awb,
                        reason=agent_response.rto_reason,
                        idempotency_key=idempotency_key,
                        customer_confirmed=customer_confirmed
                    )
                )
            )

        except Exception as error:
            print("RTO CONFIRMATION ERROR:", repr(error))
            traceback.print_exc()

            writeback_result = {
                "success": False,
                "message": "RTO confirmation failed. Please try again."
            }

    # 5. Customer opt-out
    elif agent_response.intent == "opt_out":

        payload = {
            "action": "opt_out"
        }

        idempotency_key = generate_idempotency_key(
            awb,
            "opt_out",
            payload
        )

        try:
            writeback_result, action_was_replayed = (
                execute_persistent_tms_action(
                    db=db,
                    shipment=shipment,
                    action_type="opt_out",
                    idempotency_key=idempotency_key,
                    action_function=lambda: process_customer_opt_out(
                        tms_client=tms_client,
                        awb=awb,
                        idempotency_key=idempotency_key
                    )
                )
            )

        except Exception as error:
            print("OPT-OUT TMS ERROR:", repr(error))
            traceback.print_exc()

            writeback_result = {
                "success": False,
                "message": "Local opt-out applied. TMS update failed."
            }

        # Always respect the customer's opt-out locally
        conversation.status = "opted_out"

    # 6. Landmark action is not yet connected
    elif action == "add_landmark":

        writeback_result = {
            "success": False,
            "message": "Landmark write-back is not implemented yet."
        }

    # Record successful actions in shipment timeline
    event_details = {
        "reschedule": (
            "reattempt_scheduled",
            "Delivery reattempt scheduled successfully."
        ),
        "update_address": (
            "address_updated",
            "Customer delivery address updated successfully."
        ),
        "switch_to_prepaid": (
            "payment_mode_updated",
            "Shipment payment mode changed to prepaid."
        ),
        "confirm_rto": (
            "rto_confirmed",
            "Return to origin confirmed successfully."
        ),
        "opt_out": (
            "customer_opted_out",
            "Customer opted out of further delivery messages."
        )
    }

    event_action = (
        "opt_out"
        if agent_response.intent == "opt_out"
        else action
    )

    if event_action in event_details:

        should_record_event = (
            (
                writeback_result.get("success", False)
                and not action_was_replayed
            )
            or event_action == "opt_out"
        )

        if should_record_event:
            event_type, description = event_details[event_action]

            if (
                event_action == "opt_out"
                and not writeback_result.get("success", False)
            ):
                description = (
                    "Customer opted out locally. "
                    "TMS opt-out update failed."
                )

            new_event = ShipmentEvent(
                shipment_id=shipment.id,
                event_type=event_type,
                description=description
            )

            db.add(new_event)

    # Update customer-facing response based on actual write result
    if action in [
        "reschedule",
        "update_address",
        "switch_to_prepaid",
        "confirm_rto"
    ]:

        if writeback_result.get("success"):
            response_data["reply"] = writeback_result.get(
                "message",
                "Your delivery request has been processed successfully."
            )

        else:
            response_data["reply"] = (
                "Sorry, we could not process your delivery request "
                "right now. Please try again later."
            )

    response_data["writeback"] = writeback_result

    # Save assistant message
    assistant_message = Message(
        conversation_id=conversation_id,
        sender="assistant",
        content=response_data["reply"]
    )

    db.add(assistant_message)
    db.commit()

    return {
        "conversation_id": conversation_id,
        "response": response_data
    }
