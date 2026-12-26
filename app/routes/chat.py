
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Conversation, Message
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.agent import generate_agent_response
import traceback

router = APIRouter(
    prefix="/conversations",
    tags=["AI Chat"]
)


@router.post("/{conversation_id}/chat", response_model=ChatResponse)
def chat_with_agent(
    conversation_id: int,
    request: ChatRequest,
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
            status_code=403,
            detail="Customer has opted out of messaging"
        )

    if conversation.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Conversation is not active"
        )

    conversation_history = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.id).all()

    history = []

    for message in conversation_history:
        history.append({
            "role": "assistant" if message.sender == "assistant" else "user",
            "content": message.content
        })

    customer_message = Message(
        conversation_id=conversation_id,
        sender="customer",
        content=request.customer_message
    )

    db.add(customer_message)
    db.commit()

    try:
        agent_response = generate_agent_response(
            customer_message=request.customer_message,
            ndr_reason=request.ndr_reason,
            conversation_history=history
        )

    except Exception as error:
         print("AI SERVICE ERROR:", repr(error))
         traceback.print_exc()

         raise HTTPException(
            status_code=503,
                detail="AI service is temporarily unavailable. Please try again."
            ) from error

    assistant_message = Message(
        conversation_id=conversation_id,
        sender="assistant",
        content=agent_response.reply
    )

    db.add(assistant_message)

    if agent_response.intent == "opt_out":
        conversation.status = "opted_out"

    db.commit()

    return {
        "conversation_id": conversation_id,
        "response": agent_response.model_dump()
    }
