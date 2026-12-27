
from app.services.pii_masking import mask_pii


def test_masks_phone():
    result = mask_pii("Call me at 9876543210")
    assert "9876543210" not in result
    assert "[PHONE_MASKED]" in result


def test_masks_email():
    result = mask_pii("Email me at test@example.com")
    assert "test@example.com" not in result
    assert "[EMAIL_MASKED]" in result


def test_masks_aadhaar_like_number():
    result = mask_pii("ID: 1234 5678 9012")
    assert "1234 5678 9012" not in result
    assert "[ID_MASKED]" in result


def test_preserves_normal_text():
    assert mask_pii("My delivery is late") == "My delivery is late"


def test_masks_multiple_pii():
    result = mask_pii(
        "9876543210 test@example.com"
    )
    assert "[PHONE_MASKED]" in result
    assert "[EMAIL_MASKED]" in result
