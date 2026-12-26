
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.connection import Base, get_db
from app.schemas.agent import AgentResponse
from app.routes.chat import generate_idempotency_key


# Test database
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def create_test_shipment(client):
    response = client.post(
        "/shipments/",
        json={
            "awb": "TEST123",
            "customer_name": "Test Customer",
            "customer_phone": "9876543210",
            "delivery_address": "Test Address",
            "pincode": "800001"
        }
    )

    return response.json()


def create_test_conversation(client):
    shipment = create_test_shipment(client)

    response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment["id"],
            "channel": "web_chat"
        }
    )

    return response.json()


def test_root(client):
    response = client.get("/")

    assert response.status_code == 200


def test_create_shipment(client):
    response = client.post(
        "/shipments/",
        json={
            "awb": "AWB123",
            "customer_name": "Rahul",
            "customer_phone": "9876543210",
            "delivery_address": "Patna",
            "pincode": "800001"
        }
    )

    assert response.status_code == 200
    assert response.json()["awb"] == "AWB123"


def test_duplicate_shipment(client):
    payload = {
        "awb": "AWB123",
        "customer_name": "Rahul",
        "customer_phone": "9876543210",
        "delivery_address": "Patna",
        "pincode": "800001"
    }

    client.post("/shipments/", json=payload)
    response = client.post("/shipments/", json=payload)

    assert response.status_code == 400


def test_invalid_conversation(client):
    response = client.post(
        "/conversations/",
        json={
            "shipment_id": 999,
            "channel": "web_chat"
        }
    )

    assert response.status_code == 404


def test_create_conversation(client):
    shipment = create_test_shipment(client)

    response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment["id"],
            "channel": "web_chat"
        }
    )

    assert response.status_code == 200
    assert response.json()["shipment_id"] == shipment["id"]


def test_create_message(client):
    conversation = create_test_conversation(client)

    response = client.post(
        "/messages/",
        json={
            "conversation_id": conversation["id"],
            "sender": "customer",
            "content": "Where is my order?"
        }
    )

    assert response.status_code == 200
    assert response.json()["content"] == "Where is my order?"


def test_get_messages(client):
    conversation = create_test_conversation(client)

    client.post(
        "/messages/",
        json={
            "conversation_id": conversation["id"],
            "sender": "customer",
            "content": "Hello"
        }
    )

    response = client.get(
        f"/messages/conversation/{conversation['id']}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_invalid_message(client):
    response = client.post(
        "/messages/",
        json={
            "conversation_id": 999,
            "sender": "customer",
            "content": "Hello"
        }
    )

    assert response.status_code == 404


def test_chat_endpoint(client, monkeypatch):
    from app.routes import chat as chat_route

    conversation = create_test_conversation(client)

    mock_agent_response = AgentResponse(
        intent="reschedule",
        reply="Would tomorrow morning work for delivery?",
        suggested_action="reschedule",
        delivery_date="2026-12-28",
        delivery_slot="morning",
        needs_customer_confirmation=True
    )

    monkeypatch.setattr(
        chat_route,
        "generate_agent_response",
        lambda **kwargs: mock_agent_response
    )

    monkeypatch.setattr(
        chat_route,
        "TMSClient",
        lambda: object()
    )

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={
            "customer_message": "Please deliver tomorrow.",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == conversation["id"]
    assert data["response"]["intent"] == "reschedule"
    assert data["response"]["delivery_slot"] == "morning"

    # Reschedule must not happen before customer confirmation.
    assert data["response"]["writeback"]["success"] is False

    messages = client.get(
        f"/messages/conversation/{conversation['id']}"
    )

    assert len(messages.json()) == 2


def test_chat_opt_out(client, monkeypatch):
    from app.routes import chat as chat_route

    conversation = create_test_conversation(client)

    mock_agent_response = AgentResponse(
        intent="opt_out",
        reply="You will no longer receive delivery messages.",
        suggested_action="none",
        needs_customer_confirmation=False
    )

    monkeypatch.setattr(
        chat_route,
        "generate_agent_response",
        lambda **kwargs: mock_agent_response
    )

    monkeypatch.setattr(
        chat_route,
        "TMSClient",
        lambda: object()
    )

    monkeypatch.setattr(
        chat_route,
        "process_customer_opt_out",
        lambda *args, **kwargs: {
            "success": True,
            "message": "Customer opted out successfully."
        }
    )

    response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={
            "customer_message": "STOP",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert response.status_code == 200
    assert response.json()["response"]["writeback"]["success"] is True

    # Further messages must be blocked after opt-out.
    second_response = client.post(
        f"/conversations/{conversation['id']}/chat",
        json={
            "customer_message": "Hello",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert second_response.status_code == 403


def test_idempotency_key_is_stable():
    payload_one = {
        "date": "2026-12-28",
        "slot": "morning"
    }

    payload_two = {
        "slot": "morning",
        "date": "2026-12-28"
    }

    key_one = generate_idempotency_key(
        "TEST123",
        "reschedule",
        payload_one
    )

    key_two = generate_idempotency_key(
        "TEST123",
        "reschedule",
        payload_two
    )

    assert key_one == key_two
    assert len(key_one) == 64
