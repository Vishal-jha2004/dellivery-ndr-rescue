import requests
from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient(max_retries=3)

    try:
        client._wait_for_rate_limit = Mock()

        failed_response = Mock()
        failed_response.status_code = 500
        failed_response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError("HTTP 500")
        )

        client.session.request = Mock(return_value=failed_response)

        try:
            client.post(
                "/test-endpoint",
                idempotency_key="test-write-001",
                json={"awb": "TEST123"}
            )
        except requests.exceptions.HTTPError:
            print("POST correctly raised HTTP error.")

        print("POST attempts:", client.session.request.call_count)

        assert client.session.request.call_count == 1

        # Verify missing idempotency key is rejected.
        try:
            client.post("/test-endpoint")
            raise AssertionError("Missing key was not rejected.")
        except TypeError:
            print("Missing idempotency key correctly rejected.")

        print("\nWRITE SAFETY TEST PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()