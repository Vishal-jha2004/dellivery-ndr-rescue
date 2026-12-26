from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient()

    try:
        # Test 1: Retry-After in seconds
        response = Mock()
        response.headers = {"Retry-After": "5"}

        delay = client._retry_delay(0, response)
        print("Seconds format:", delay)
        assert delay == 5

        # Test 2: Retry-After as HTTP date
        future_date = datetime.now(timezone.utc) + timedelta(seconds=10)

        response.headers = {
            "Retry-After": format_datetime(future_date, usegmt=True)
        }

        delay = client._retry_delay(0, response)
        print("HTTP-date format:", delay)
        assert 0 <= delay <= 10

        # Test 3: Invalid Retry-After fallback
        response.headers = {"Retry-After": "invalid"}

        delay = client._retry_delay(0, response)
        print("Invalid header fallback:", delay)
        assert delay == 1

        print("\nRETRY-AFTER TEST PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()