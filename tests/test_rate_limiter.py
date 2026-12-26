
from types import SimpleNamespace
from unittest.mock import Mock

import app.integrations.tms_client as tms_module
from app.integrations.tms_client import TMSClient


def test_rate_limiter():
    client = TMSClient(
        base_url="https://example.com",
        api_key="test-key",
        max_requests=2,
        window_seconds=2
    )

    fake_clock = {"now": 0.0}
    sleep_calls = []

    def fake_monotonic():
        return fake_clock["now"]

    def fake_sleep(seconds):
        sleep_calls.append(seconds)
        fake_clock["now"] += seconds

    original_time = tms_module.time

    try:
        tms_module.time = SimpleNamespace(
            monotonic=fake_monotonic,
            sleep=fake_sleep
        )

        # First two requests should pass immediately.
        client._wait_for_rate_limit()
        client._wait_for_rate_limit()

        assert len(sleep_calls) == 0

        # Third request should wait until the first slots expire.
        client._wait_for_rate_limit()

        assert len(sleep_calls) == 1
        assert sleep_calls[0] == 2
        assert len(client.request_times) == 1

        print("First two requests: PASSED")
        print("Third request waiting: PASSED")
        print("Window expiration: PASSED")
        print("\nRATE LIMITER TEST PASSED!")

    finally:
        tms_module.time = original_time
        client.close()


if __name__ == "__main__":
    test_rate_limiter()