
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database.connection import Base, get_db
from app.routes import eval as eval_routes


# Isolated in-memory test database
engine = create_engine(
    "sqlite://",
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

    test_client = TestClient(app)

    yield test_client

    test_client.close()
    app.dependency_overrides.clear()
    eval_routes.eval_sessions.clear()
    Base.metadata.drop_all(bind=engine)


class FakeTMSClient:

    def __init__(self, api_key=None):
        self.api_key = api_key

    def get_shipment(self, awb):
        return SimpleNamespace(
            json=lambda: {
                "data": {
                    "awb": awb,
                    "status": "ndr_open",
                    "address": {
                        "line1": "Test Address",
                        "pincode": "800001"
                    }
                }
            }
        )

    def get_all_pages(self, path, params=None):
        return [
            {
                "awb": "TEST123",
                "reason_code": "customer_unavailable",
                "courier_remark": "Customer not available",
                "customer": {
                    "name": "Test Customer",
                    "phone": "9876543210",
                    "preferred_language": "hi"
                }
            }
        ]


def start_payload():
    return {
        "awb": "TEST123",
        "tms_api_key": "test-api-key"
    }


def test_start_evaluation_conversation(client, monkeypatch):

    monkeypatch.setattr(
        eval_routes,
        "TMSClient",
        FakeTMSClient
    )

    response = client.post(
        "/api/eval/conversations",
        json=start_payload()
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["conversation_id"], int)
    assert isinstance(data["messages"], list)

    session = eval_routes.eval_sessions[data["conversation_id"]]

    assert session["api_key"] == "test-api-key"
    assert session["ndr_reason"] == "customer_unavailable"
    assert session["language"] == "hi"


def test_start_evaluation_with_unknown_shipment(client, monkeypatch):

    class UnknownShipmentTMS(FakeTMSClient):

        def get_shipment(self, awb):
            return SimpleNamespace(
                json=lambda: {
                    "data": {
                        "awb": "UNKNOWN"
                    }
                }
            )

    monkeypatch.setattr(
        eval_routes,
        "TMSClient",
        UnknownShipmentTMS
    )

    response = client.post(
        "/api/eval/conversations",
        json=start_payload()
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Shipment not found."


def test_start_evaluation_without_open_ndr(client, monkeypatch):

    class NoNDRTMS(FakeTMSClient):

        def get_all_pages(self, path, params=None):
            return []

    monkeypatch.setattr(
        eval_routes,
        "TMSClient",
        NoNDRTMS
    )

    response = client.post(
        "/api/eval/conversations",
        json=start_payload()
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No open NDR found for this shipment."


def test_send_evaluation_message(client, monkeypatch):

    monkeypatch.setattr(
        eval_routes,
        "TMSClient",
        FakeTMSClient
    )

    captured = {}

    def fake_chat_with_agent(
        conversation_id,
        request,
        db,
        tms_api_key=None
    ):
        captured["conversation_id"] = conversation_id
        captured["message"] = request.customer_message
        captured["ndr_reason"] = request.ndr_reason
        captured["api_key"] = tms_api_key

        return {
            "response": {
                "reply": "Kal delivery ke liye kaunsa samay theek rahega?"
            }
        }

    monkeypatch.setattr(
        eval_routes,
        "chat_with_agent",
        fake_chat_with_agent
    )

    start_response = client.post(
        "/api/eval/conversations",
        json=start_payload()
    )

    conversation_id = start_response.json()["conversation_id"]

    response = client.post(
        f"/api/eval/conversations/{conversation_id}/messages",
        json={"text": "Please deliver tomorrow"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == conversation_id
    assert isinstance(data["messages"], list)
    assert data["messages"][0]["text"] == (
        "Kal delivery ke liye kaunsa samay theek rahega?"
    )

    assert captured["conversation_id"] == conversation_id
    assert captured["message"] == "Please deliver tomorrow"
    assert captured["api_key"] == "test-api-key"
    assert "customer_unavailable" in captured["ndr_reason"]


def test_send_message_for_unknown_evaluation_session(client):

    response = client.post(
        "/api/eval/conversations/99999/messages",
        json={"text": "Hello"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Evaluation conversation not found."


def test_evaluation_requires_valid_request_fields(client):

    response = client.post(
        "/api/eval/conversations",
        json={"awb": "TEST123"}
    )

    assert response.status_code == 422
