from datetime import datetime

from app.services.reattempt import validate_reattempt


def test_valid_reattempt(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 26, 12, 0, tzinfo=tz)

    monkeypatch.setattr(
        "app.services.reattempt.datetime",
        FixedDateTime
    )

    valid, message = validate_reattempt(
        "2026-12-28",
        "morning"
    )

    assert valid is True


def test_past_date(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 26, 12, 0, tzinfo=tz)

    monkeypatch.setattr(
        "app.services.reattempt.datetime",
        FixedDateTime
    )

    valid, message = validate_reattempt(
        "2026-12-25",
        "morning"
    )

    assert valid is False


def test_sunday_not_allowed(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 26, 12, 0, tzinfo=tz)

    monkeypatch.setattr(
        "app.services.reattempt.datetime",
        FixedDateTime
    )

    valid, message = validate_reattempt(
        "2026-12-27",
        "afternoon"
    )

    assert valid is False


def test_date_more_than_three_days_ahead(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 26, 12, 0, tzinfo=tz)

    monkeypatch.setattr(
        "app.services.reattempt.datetime",
        FixedDateTime
    )

    valid, message = validate_reattempt(
        "2026-12-30",
        "evening"
    )

    assert valid is False


def test_invalid_slot(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 26, 12, 0, tzinfo=tz)

    monkeypatch.setattr(
        "app.services.reattempt.datetime",
        FixedDateTime
    )

    valid, message = validate_reattempt(
        "2026-12-28",
        "night"
    )

    assert valid is False


def test_invalid_date_format():
    valid, message = validate_reattempt(
        "28-12-2026",
        "morning"
    )

    assert valid is False