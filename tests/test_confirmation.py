from app.services.confirmation import (
    is_customer_confirmed,
    was_confirmation_requested
)


def test_customer_confirmation():
    assert is_customer_confirmed("Yes, tomorrow is fine.") is True


def test_customer_not_confirmed():
    assert is_customer_confirmed("No, tomorrow is not possible.") is False


def test_hindi_confirmation():
    assert is_customer_confirmed("हाँ, कल ठीक है।") is True


def test_confirmation_was_requested():
    history = [
        {
            "role": "assistant",
            "content": "Sure, would you like to confirm delivery tomorrow?"
        }
    ]

    assert was_confirmation_requested(history) is True


def test_confirmation_not_requested():
    history = [
        {
            "role": "assistant",
            "content": "Could you please share your address?"
        }
    ]

    assert was_confirmation_requested(history) is False