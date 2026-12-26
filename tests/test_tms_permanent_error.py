import requests
from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient(max_retries=3)

    try:
        client._wait_for_rate_limit = Mock()

        failed_response = Mock()
        failed_response.status_code = 404
        failed_response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError("HTTP 404")
        )

        client.session.request = Mock(return_value=failed_response)

        try:
            client.get("/test-endpoint")
        except requests.exceptions.HTTPError:
            print("HTTP 404 correctly raised.")

        print("Request attempts:", client.session.request.call_count)

        assert client.session.request.call_count == 1

        print("\nPERMANENT ERROR TEST PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()