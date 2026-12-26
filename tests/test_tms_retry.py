import logging
from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient(max_retries=1)

    try:
        client._wait_for_rate_limit = Mock()

        failed_response = Mock()
        failed_response.status_code = 500
        failed_response.headers = {}
        failed_response.close.return_value = None

        success_response = Mock()
        success_response.status_code = 200
        success_response.raise_for_status.return_value = None

        client.session.request = Mock(
            side_effect=[failed_response, success_response]
        )

        # Avoid waiting during the test.
        import app.integrations.tms_client as module
        module.time.sleep = Mock()

        logging.basicConfig(level=logging.WARNING)

        response = client.get("/test-endpoint")

        print("Final status:", response.status_code)
        print("Request attempts:", client.session.request.call_count)

        assert response.status_code == 200
        assert client.session.request.call_count == 2

        print("\nRETRY TEST PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()