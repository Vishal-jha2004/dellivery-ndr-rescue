
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base
from app.database.models import Shipment, ShipmentEvent, TMSAction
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

    shipment = Shipment(awb="TIMELINE123")
    session.add(shipment)
    session.commit()
    session.refresh(shipment)

    yield session, shipment

    session.close()
    Base.metadata.drop_all(bind=engine)


def record_event(db, shipment, result, replayed, action_type):
    if result.get("success") and not replayed:
        event_types = {
            "reschedule": "reattempt_scheduled",
            "update_address": "address_updated",
            "switch_to_prepaid": "payment_mode_updated",
            "confirm_rto": "rto_confirmed"
        }

        event = ShipmentEvent(
            shipment_id=shipment.id,
            event_type=event_types[action_type],
            description="Action completed successfully."
        )

        db.add(event)
        db.commit()


def test_successful_action_creates_timeline_event(db):
    session, shipment = db

    result, replayed = execute_persistent_tms_action(
        session,
        shipment,
        "reschedule",
        "timeline-key-1",
        lambda: {
            "success": True,
            "message": "Delivery scheduled."
        }
    )

    record_event(
        session, shipment, result, replayed, "reschedule"
    )

    events = session.query(ShipmentEvent).filter_by(
        shipment_id=shipment.id
    ).all()

    assert len(events) == 1
    assert events[0].event_type == "reattempt_scheduled"


def test_failed_action_does_not_create_timeline_event(db):
    session, shipment = db

    result, replayed = execute_persistent_tms_action(
        session,
        shipment,
        "reschedule",
        "timeline-key-2",
        lambda: {
            "success": False,
            "message": "Scheduling failed."
        }
    )

    record_event(
        session, shipment, result, replayed, "reschedule"
    )

    events = session.query(ShipmentEvent).filter_by(
        shipment_id=shipment.id
    ).all()

    assert len(events) == 0


def test_replayed_action_does_not_create_duplicate_event(db):
    session, shipment = db

    action = lambda: {
        "success": True,
        "message": "Delivery scheduled."
    }

    first_result, first_replayed = execute_persistent_tms_action(
        session, shipment, "reschedule", "timeline-key-3", action
    )

    record_event(
        session, shipment, first_result, first_replayed, "reschedule"
    )

    second_result, second_replayed = execute_persistent_tms_action(
        session, shipment, "reschedule", "timeline-key-3", action
    )

    record_event(
        session, shipment, second_result, second_replayed, "reschedule"
    )

    events = session.query(ShipmentEvent).filter_by(
        shipment_id=shipment.id
    ).all()

    assert second_replayed is True
    assert len(events) == 1
