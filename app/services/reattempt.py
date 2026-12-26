from datetime import date, datetime, timedelta
from datetime import timezone


IST = timezone(timedelta(hours=5, minutes=30))


def validate_reattempt(date_value, slot):
    today = datetime.now(IST).date()

    try:
        delivery_date = date.fromisoformat(date_value)
    except (ValueError, TypeError):
        return False, "Invalid date format. Use YYYY-MM-DD."

    if delivery_date < today:
        return False, "Delivery date cannot be in the past."

    if delivery_date > today + timedelta(days=3):
        return False, "Delivery date cannot be more than 3 days ahead."

    if delivery_date.weekday() == 6:
        return False, "Sunday delivery is not allowed."

    if slot not in ["morning", "afternoon", "evening"]:
        return False, "Invalid delivery slot."

    return True, "Valid reattempt request."