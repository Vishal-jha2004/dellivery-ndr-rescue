
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.connection import Base, get_db
from app.schemas.agent import AgentResponse


test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


@pytest.fixture
def client():
    Base.metadata.create_all(bind=test_engine)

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
    Base.metadata.drop_all(bind=test_engine)


def test_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Dellivery NDR Rescue API is running successfully"


def test_create_shipment(client):
    response = client.post(
        "/shipments/",
        json={
            "awb": "AUTO_TEST_001",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001",
            "status": "ndr_open"
        }
    )

    assert response.status_code == 200
    assert response.json()["awb"] == "AUTO_TEST_001"


def test_duplicate_shipment(client):
    shipment_data = {
        "awb": "AUTO_TEST_002",
        "customer_name": "Test User",
        "customer_phone": "9999999999",
        "delivery_address": "Patna, Bihar",
        "pincode": "800001",
        "status": "ndr_open"
    }

    first_response = client.post("/shipments/", json=shipment_data)
    second_response = client.post("/shipments/", json=shipment_data)

    assert first_response.status_code == 200
    assert second_response.status_code == 400


def test_invalid_conversation(client):
    response = client.post(
        "/conversations/",
        json={
            "shipment_id": 99999,
            "channel": "web_chat"
        }
    )

    assert response.status_code == 404


def test_create_conversation(client):
    shipment_response = client.post(
        "/shipments/",
        json={
            "awb": "AUTO_TEST_003",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001",
            "status": "ndr_open"
        }
    )

    shipment_id = shipment_response.json()["id"]

    response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment_id,
            "channel": "web_chat"
        }
    )

    assert response.status_code == 200
    assert response.json()["shipment_id"] == shipment_id


def test_create_message(client):
    shipment_response = client.post(
        "/shipments/",
        json={
            "awb": "AUTO_TEST_004",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001",
            "status": "ndr_open"
        }
    )

    shipment_id = shipment_response.json()["id"]

    conversation_response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment_id,
            "channel": "web_chat"
        }
    )

    conversation_id = conversation_response.json()["id"]

    response = client.post(
        "/messages/",
        json={
            "conversation_id": conversation_id,
            "sender": "customer",
            "content": "Please reschedule my delivery."
        }
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == conversation_id

def test_get_messages(client):
    shipment_response = client.post(
        "/shipments/",
        json={
            "awb": "AUTO_TEST_005",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001",
            "status": "ndr_open"
        }
    )

    shipment_id = shipment_response.json()["id"]

    conversation_response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment_id,
            "channel": "web_chat"
        }
    )

    conversation_id = conversation_response.json()["id"]

    client.post(
        "/messages/",
        json={
            "conversation_id": conversation_id,
            "sender": "customer",
            "content": "Hello"
        }
    )

    response = client.get(
        f"/messages/conversation/{conversation_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["content"] == "Hello"


def test_invalid_message(client):
    response = client.post(
        "/messages/",
        json={
            "conversation_id": 99999,
            "sender": "customer",
            "content": "Hello"
        }
    )

    assert response.status_code == 404

def test_chat_endpoint(client, monkeypatch):
    shipment_response = client.post(
        "/shipments/",
        json={
            "awb": "CHAT_TEST_001",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001"
        }
    )

    shipment_id = shipment_response.json()["id"]

    conversation_response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment_id,
            "channel": "web_chat"
        }
    )

    conversation_id = conversation_response.json()["id"]

    def mock_agent_response(**kwargs):
        return AgentResponse(
            intent="reschedule",
            reply="Would tomorrow work for delivery?",
            suggested_action="reschedule",
            delivery_slot="tomorrow",
            needs_customer_confirmation=True
        )

    monkeypatch.setattr(
        "app.routes.chat.generate_agent_response",
        mock_agent_response
    )

    response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={
            "customer_message": "Please deliver tomorrow.",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert response.status_code == 200
    assert response.json()["response"]["intent"] == "reschedule"

    messages_response = client.get(
        f"/messages/conversation/{conversation_id}"
    )

    messages = messages_response.json()

    assert len(messages) == 2
    assert messages[0]["sender"] == "customer"
    assert messages[1]["sender"] == "assistant"


def test_chat_opt_out(client, monkeypatch):
    shipment_response = client.post(
        "/shipments/",
        json={
            "awb": "CHAT_TEST_002",
            "customer_name": "Test User",
            "customer_phone": "9999999999",
            "delivery_address": "Patna, Bihar",
            "pincode": "800001"
        }
    )

    shipment_id = shipment_response.json()["id"]

    conversation_response = client.post(
        "/conversations/",
        json={
            "shipment_id": shipment_id,
            "channel": "web_chat"
        }
    )

    conversation_id = conversation_response.json()["id"]

    def mock_opt_out_response(**kwargs):
        return AgentResponse(
            intent="opt_out",
            reply="You will no longer receive delivery messages.",
            suggested_action="none"
        )

    monkeypatch.setattr(
        "app.routes.chat.generate_agent_response",
        mock_opt_out_response
    )

    first_response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={
            "customer_message": "STOP",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert first_response.status_code == 200

    second_response = client.post(
        f"/conversations/{conversation_id}/chat",
        json={
            "customer_message": "Hello",
            "ndr_reason": "Customer unavailable"
        }
    )

    assert second_response.status_code == 403