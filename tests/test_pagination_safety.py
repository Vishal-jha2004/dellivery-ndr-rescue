from unittest.mock import Mock

from app.integrations.tms_client import TMSClient


def make_response(data, next_page=None):
    response = Mock()
    response.json.return_value = {
        "data": data,
        "next_page": next_page
    }
    return response


def main():
    client = TMSClient()

    try:
        # Test 1: Normal two-page pagination
        client.get = Mock(side_effect=[
            make_response([{"id": 1}], 2),
            make_response([{"id": 2}], None)
        ])

        records = client.get_all_pages("/test")

        assert len(records) == 2
        assert client.get.call_count == 2
        print("Normal pagination: PASSED")

        # Test 2: Empty response
        client.get = Mock(return_value=make_response([], None))

        records = client.get_all_pages("/test")

        assert records == []
        assert client.get.call_count == 1
        print("Empty response: PASSED")

        # Test 3: Repeated next_page
        client.get = Mock(side_effect=[
            make_response([{"id": 1}], 2),
            make_response([{"id": 2}], 2)
        ])

        try:
            client.get_all_pages("/test")
            raise AssertionError("Pagination loop was not detected.")
        except ValueError as error:
            assert "loop detected" in str(error).lower()

        assert client.get.call_count == 2
        print("Repeated page protection: PASSED")

        print("\nALL PAGINATION SAFETY TESTS PASSED!")

    finally:
        client.close()


if __name__ == "__main__":
    main()