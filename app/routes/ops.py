
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import (
    Shipment,
    Conversation,
    Message,
    ShipmentEvent
)

router = APIRouter(
    prefix="/ops",
    tags=["Operations Dashboard"]
)


@router.get("/shipments")
def get_ops_shipments(
    status: str = "all",
    db: Session = Depends(get_db)
):
    query = db.query(Shipment)

    status_map = {
        "open": ["ndr_open", "open"],
        "resolved": ["resolved", "reattempt_scheduled"],
        "rto": ["rto", "rto_confirmed"]
    }

    if status != "all":
        if status not in status_map:
            raise HTTPException(
                status_code=400,
                detail="Invalid status filter"
            )

        query = query.filter(
            Shipment.status.in_(status_map[status])
        )

    shipments = query.order_by(
        Shipment.created_at.desc()
    ).all()

    result = []

    for shipment in shipments:
        latest_conversation = (
            db.query(Conversation)
            .filter(
                Conversation.shipment_id == shipment.id
            )
            .order_by(Conversation.created_at.desc())
            .first()
        )

        result.append({
            "id": shipment.id,
            "awb": shipment.awb,
            "customer_name": shipment.customer_name,
            "status": shipment.status,
            "pincode": shipment.pincode,
            "conversation_id": (
                latest_conversation.id
                if latest_conversation else None
            ),
            "conversation_status": (
                latest_conversation.status
                if latest_conversation else None
            )
        })

    return result


@router.get("/conversations/{conversation_id}/messages")
def get_ops_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()

    return [
        {
            "id": message.id,
            "sender": message.sender,
            "content": message.content,
            "created_at": message.created_at
        }
        for message in messages
    ]


@router.post("/conversations/{conversation_id}/takeover")
def takeover_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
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
            status_code=400,
            detail="Cannot take over an opted-out conversation"
        )

    conversation.status = "human_takeover"
    db.commit()

    return {
        "success": True,
        "message": "Human takeover enabled",
        "conversation_id": conversation_id
    }


@router.post("/conversations/{conversation_id}/resume")
def resume_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    if conversation.status != "human_takeover":
        raise HTTPException(
            status_code=400,
            detail="Conversation is not under human takeover"
        )

    conversation.status = "active"
    db.commit()

    return {
        "success": True,
        "message": "AI conversation resumed",
        "conversation_id": conversation_id
    }


@router.get("/metrics")
def get_ops_metrics(db: Session = Depends(get_db)):
    total_shipments = db.query(Shipment).count()

    contacted = (
        db.query(Shipment.id)
        .join(Conversation)
        .distinct()
        .count()
    )

    resolved = db.query(Shipment).filter(
        Shipment.status.in_([
            "resolved",
            "reattempt_scheduled"
        ])
    ).count()

    rescued = db.query(ShipmentEvent).filter(
        ShipmentEvent.event_type == "reattempt_scheduled"
    ).distinct(
        ShipmentEvent.shipment_id
    ).count()

    rescued_percent = (
        round((rescued / total_shipments) * 100, 2)
        if total_shipments else 0
    )

    resolution_times = []

    for shipment in db.query(Shipment).all():
        first_resolution_event = (
            db.query(ShipmentEvent)
            .filter(
                ShipmentEvent.shipment_id == shipment.id,
                ShipmentEvent.event_type.in_([
                    "reattempt_scheduled",
                    "rto_confirmed"
                ])
            )
            .order_by(ShipmentEvent.created_at.asc())
            .first()
        )

        if first_resolution_event and shipment.created_at:
            duration = (
                first_resolution_event.created_at
                - shipment.created_at
            ).total_seconds() / 60

            if duration >= 0:
                resolution_times.append(duration)

    average_resolution_minutes = (
        round(
            sum(resolution_times) / len(resolution_times),
            2
        )
        if resolution_times else 0
    )

    return {
        "total_shipments": total_shipments,
        "contacted": contacted,
        "resolved": resolved,
        "rescued": rescued,
        "rescued_percent": rescued_percent,
        "average_resolution_minutes": average_resolution_minutes
    }
