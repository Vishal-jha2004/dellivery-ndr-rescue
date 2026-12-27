
import re


def mask_pii(text: str) -> str:
    if not text:
        return text

    # Mask email addresses
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL_MASKED]",
        text
    )

    # Mask Indian mobile numbers
    text = re.sub(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)",
        "[PHONE_MASKED]",
        text
    )

    # Mask 12-digit Aadhaar-like numbers
    text = re.sub(
        r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)",
        "[ID_MASKED]",
        text
    )

    return text
