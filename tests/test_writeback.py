from app.services.writeback import (
    schedule_delivery_reattempt,
    update_customer_address, switch_customer_to_prepaid,
    confirm_return_to_origin, process_customer_opt_out
)


class MockTMSClient:

    def __init__(self):
        self.calls = []

    def schedule_reattempt(self, **kwargs):
        self.calls.append(kwargs)

        class MockResponse:
            def json(self):
                return {"status": "scheduled"}

        return MockResponse()


def test_unconfirmed_request_blocked():
    client = MockTMSClient()

    result = schedule_delivery_reattempt(
        client,
        "AWB123",
        "2026-12-28",
        "morning",
        "Customer requested",
        "key-1",
        False
    )

    assert result["success"] is False
    assert len(client.calls) == 0


def test_invalid_date_blocked():
    client = MockTMSClient()

    result = schedule_delivery_reattempt(
        client,
        "AWB123",
        "2026-12-27",
        "morning",
        "Customer requested",
        "key-2",
        True
    )

    assert result["success"] is False
    assert len(client.calls) == 0


def test_valid_reattempt():
    client = MockTMSClient()

    result = schedule_delivery_reattempt(
        client,
        "AWB123",
        "2026-12-28",
        "morning",
        "Customer requested",
        "key-3",
        True
    )

    assert result["success"] is True
    assert len(client.calls) == 1
    assert client.calls[0]["idempotency_key"] == "key-3"
    assert result["tms_response"]["status"] == "scheduled"


def test_missing_idempotency_key():
    client = MockTMSClient()

    result = schedule_delivery_reattempt(
        client,
        "AWB123",
        "2026-12-28",
        "morning",
        "Customer requested",
        "",
        True
    )

    assert result["success"] is False
    assert len(client.calls) == 0

class MockAddressTMSClient:

    def __init__(self, pincode_data):
        self.pincode_data = pincode_data
        self.address_calls = []

    def check_pincode(self, pincode):
        class MockResponse:
            def __init__(self, data):
                self.data = data

            def json(self):
                return self.data

        return MockResponse(self.pincode_data)

    def update_address(self, **kwargs):
        self.address_calls.append(kwargs)

        class MockResponse:
            def json(self):
                return {"status": "updated"}

        return MockResponse()


def test_unserviceable_pincode_blocked():
    client = MockAddressTMSClient({
        "pincode": "800001",
        "valid": True,
        "serviceable": False
    })

    result = update_customer_address(
        client, "AWB123", "New Street", "Near School",
        "Patna", "800001", "key-4", True
    )

    assert result["success"] is False
    assert len(client.address_calls) == 0


def test_invalid_pincode_blocked():
    client = MockAddressTMSClient({
        "pincode": "000000",
        "valid": False,
        "serviceable": False
    })

    result = update_customer_address(
        client, "AWB123", "New Street", "Near School",
        "Patna", "000000", "key-5", True
    )

    assert result["success"] is False
    assert len(client.address_calls) == 0


def test_serviceable_address_updated():
    client = MockAddressTMSClient({
        "pincode": "800001",
        "valid": True,
        "serviceable": True
    })

    result = update_customer_address(
        client, "AWB123", "New Street", "Near School",
        "Patna", "800001", "key-6", True
    )

    assert result["success"] is True
    assert len(client.address_calls) == 1
    assert client.address_calls[0]["idempotency_key"] == "key-6"
    assert result["tms_response"]["status"] == "updated"

class MockPrepaidTMSClient:

    def __init__(self):
        self.calls = []

    def switch_to_prepaid(self, **kwargs):
        self.calls.append(kwargs)

        class MockResponse:
            def json(self):
                return {"status": "prepaid"}

        return MockResponse()


def test_prepaid_without_confirmation_blocked():
    client = MockPrepaidTMSClient()

    result = switch_customer_to_prepaid(
        client, "AWB123", "key-7", False
    )

    assert result["success"] is False
    assert len(client.calls) == 0


def test_prepaid_with_confirmation():
    client = MockPrepaidTMSClient()

    result = switch_customer_to_prepaid(
        client, "AWB123", "key-8", True
    )

    assert result["success"] is True
    assert len(client.calls) == 1
    assert client.calls[0]["idempotency_key"] == "key-8"
    assert result["tms_response"]["status"] == "prepaid"


def test_prepaid_missing_idempotency_key():
    client = MockPrepaidTMSClient()

    result = switch_customer_to_prepaid(
        client, "AWB123", "", True
    )

    assert result["success"] is False
    assert len(client.calls) == 0

class MockRTOTMSClient:

    def __init__(self):
        self.calls = []

    def confirm_rto(self, **kwargs):
        self.calls.append(kwargs)

        class MockResponse:
            def json(self):
                return {"status": "rto_confirmed"}

        return MockResponse()


def test_rto_without_confirmation_blocked():
    client = MockRTOTMSClient()

    result = confirm_return_to_origin(
        client, "AWB123", "Customer refused", "key-9", False
    )

    assert result["success"] is False
    assert len(client.calls) == 0


def test_rto_with_confirmation():
    client = MockRTOTMSClient()

    result = confirm_return_to_origin(
        client, "AWB123", "Customer refused", "key-10", True
    )

    assert result["success"] is True
    assert len(client.calls) == 1
    assert client.calls[0]["idempotency_key"] == "key-10"
    assert result["tms_response"]["status"] == "rto_confirmed"


def test_rto_without_reason_blocked():
    client = MockRTOTMSClient()

    result = confirm_return_to_origin(
        client, "AWB123", "", "key-11", True
    )

    assert result["success"] is False
    assert len(client.calls) == 0

class MockOptOutTMSClient:

    def __init__(self):
        self.calls = []

    def opt_out(self, **kwargs):
        self.calls.append(kwargs)

        class MockResponse:
            def json(self):
                return {"status": "opted_out"}

        return MockResponse()


def test_customer_opt_out_success():
    client = MockOptOutTMSClient()

    result = process_customer_opt_out(
        client, "AWB123", "key-12"
    )

    assert result["success"] is True
    assert len(client.calls) == 1
    assert client.calls[0]["idempotency_key"] == "key-12"
    assert result["tms_response"]["status"] == "opted_out"


def test_opt_out_missing_idempotency_key():
    client = MockOptOutTMSClient()

    result = process_customer_opt_out(
        client, "AWB123", ""
    )

    assert result["success"] is False
    assert len(client.calls) == 0