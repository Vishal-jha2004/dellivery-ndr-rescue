from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient()

    try:
        fake_response = Mock()
        fake_response.status_code = 200
        fake_response.headers = {}
        fake_response.raise_for_status.return_value = None

        client.session.request = Mock(return_value=fake_response)

        response = client.post(
            "/test-endpoint",
            idempotency_key="test-reschedule-001",
            json={"awb": "TEST123"}
        )

        actual_call = client.session.request.call_args
        sent_headers = actual_call.kwargs["headers"]

        print("Response status:", response.status_code)
        print("Idempotency header:", sent_headers.get("Idempotency-Key"))
        print("Request count:", client.session.request.call_count)

        assert sent_headers["Idempotency-Key"] == "test-reschedule-001"
        assert client.session.request.call_count == 1

        print("\nIDEMPOTENCY TEST PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()