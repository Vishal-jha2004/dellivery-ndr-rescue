from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text
)
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Shipment(Base):
    __tablename__ = "shipments"

    id = Column(Integer, primary_key=True, index=True)
    awb = Column(String, unique=True, index=True, nullable=False)
    customer_name = Column(String, nullable=True)
    customer_phone = Column(String, nullable=True)
    delivery_address = Column(Text, nullable=True)
    pincode = Column(String, nullable=True)
    status = Column(String, default="ndr_open")

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    conversations = relationship(
        "Conversation",
        back_populates="shipment",
        cascade="all, delete-orphan"
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    shipment_id = Column(
        Integer,
        ForeignKey("shipments.id"),
        nullable=False
    )

    status = Column(String, default="active")
    channel = Column(String, default="web_chat")

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    shipment = relationship(
        "Shipment",
        back_populates="conversations"
    )

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(
        Integer,
        ForeignKey("conversations.id"),
        nullable=False
    )

    sender = Column(String, nullable=False)
    content = Column(Text, nullable=False)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )