from app.integrations.tms_client import TMSClient


def test_tms_read_methods(monkeypatch):
    client = TMSClient(
        base_url="https://example.com",
        api_key="test-key"
    )

    calls = []

    def mock_get(path, **kwargs):
        calls.append((path, kwargs))
        return {"success": True}

    monkeypatch.setattr(client, "get", mock_get)

    client.get_shipment("AWB123")
    client.check_pincode("800001")

    assert calls[0][0] == "/v1/shipments/AWB123"
    assert calls[1][0] == "/v1/pincodes/800001"


def test_tms_write_methods(monkeypatch):
    client = TMSClient(
        base_url="https://example.com",
        api_key="test-key"
    )

    calls = []

    def mock_post(path, *, idempotency_key, **kwargs):
        calls.append({
            "path": path,
            "idempotency_key": idempotency_key,
            "kwargs": kwargs
        })
        return {"success": True}

    monkeypatch.setattr(client, "post", mock_post)

    client.schedule_reattempt(
        "AWB123", "2026-12-28", "morning",
        "Customer requested", "key-1"
    )

    client.update_address(
        "AWB123", "New Street", "Near School",
        "Patna", "800001", "key-2"
    )

    client.switch_to_prepaid("AWB123", "key-3")
    client.confirm_rto("AWB123", "Customer refused", "key-4")
    client.opt_out("AWB123", "key-5")

    assert len(calls) == 5

    assert calls[0]["path"] == "/v1/shipments/AWB123/reattempt"
    assert calls[0]["kwargs"]["json"]["slot"] == "morning"

    assert calls[1]["path"] == "/v1/shipments/AWB123/address"
    assert calls[1]["kwargs"]["json"]["pincode"] == "800001"

    assert calls[2]["kwargs"]["json"] == {"mode": "prepaid"}
    assert calls[3]["kwargs"]["json"] == {"reason": "Customer refused"}
    assert calls[4]["kwargs"]["json"] == {}

    assert [call["idempotency_key"] for call in calls] == [
        "key-1", "key-2", "key-3", "key-4", "key-5"
    ]