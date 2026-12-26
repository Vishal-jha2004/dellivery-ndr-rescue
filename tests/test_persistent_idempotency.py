
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.database.models import Shipment, TMSAction
from app.routes.chat import execute_persistent_tms_action


@pytest.fixture
def db():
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

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    shipment = Shipment(awb="TEST123")
    session.add(shipment)
    session.commit()
    session.refresh(shipment)

    yield session, shipment

    session.close()
    Base.metadata.drop_all(bind=engine)


def test_completed_action_is_not_executed_again(db):
    session, shipment = db
    call_count = 0

    def action():
        nonlocal call_count
        call_count += 1
        return {"success": True, "message": "Scheduled"}

    first_result, first_replayed = execute_persistent_tms_action(
        session, shipment, "reschedule", "key-123", action
    )

    second_result, second_replayed = execute_persistent_tms_action(
        session, shipment, "reschedule", "key-123", action
    )

    assert first_result["success"] is True
    assert first_replayed is False
    assert second_result["success"] is True
    assert second_replayed is True
    assert call_count == 1


def test_failed_action_can_be_retried(db):
    session, shipment = db
    call_count = 0

    def failed_action():
        nonlocal call_count
        call_count += 1
        return {"success": False, "message": "Temporary failure"}

    execute_persistent_tms_action(
        session, shipment, "reschedule", "key-456", failed_action
    )

    def successful_action():
        nonlocal call_count
        call_count += 1
        return {"success": True, "message": "Scheduled"}

    result, replayed = execute_persistent_tms_action(
        session, shipment, "reschedule", "key-456", successful_action
    )

    assert result["success"] is True
    assert replayed is False
    assert call_count == 2

    action_record = session.query(TMSAction).filter_by(
        idempotency_key="key-456"
    ).first()

    assert action_record.status == "completed"


def test_pending_action_can_be_retried(db):
    session, shipment = db

    pending_action = TMSAction(
        shipment_id=shipment.id,
        action_type="reschedule",
        idempotency_key="key-789",
        status="pending"
    )

    session.add(pending_action)
    session.commit()

    result, replayed = execute_persistent_tms_action(
        session,
        shipment,
        "reschedule",
        "key-789",
        lambda: {"success": True, "message": "Scheduled"}
    )

    assert result["success"] is True
    assert replayed is False

    action_record = session.query(TMSAction).filter_by(
        idempotency_key="key-789"
    ).first()

    assert action_record.status == "completed"


def test_same_key_creates_only_one_action_record(db):
    session, shipment = db

    action = lambda: {"success": True, "message": "Scheduled"}

    execute_persistent_tms_action(
        session, shipment, "reschedule", "key-999", action
    )

    execute_persistent_tms_action(
        session, shipment, "reschedule", "key-999", action
    )

    records = session.query(TMSAction).filter_by(
        idempotency_key="key-999"
    ).all()

    assert len(records) == 1
