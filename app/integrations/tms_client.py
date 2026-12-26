
import os
import time
import threading
from collections import deque
import logging
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class TMSClient:
    """Reusable client for communicating with Dellivery TMS."""

    RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        base_url=None,
        api_key=None,
        timeout=30,
        max_requests=30,
        window_seconds=60,
        max_retries=3
    ):
        self.base_url = (
            base_url or os.getenv("TMS_BASE_URL")
        )

        self.api_key = (
            api_key or os.getenv("TMS_API_KEY")
        )

        if not self.base_url or not self.api_key:
            raise ValueError(
                "TMS_BASE_URL or TMS_API_KEY missing in .env"
            )

        if timeout <= 0:
            raise ValueError("timeout must be greater than zero")

        if max_requests <= 0:
            raise ValueError("max_requests must be greater than zero")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be greater than zero")

        if max_retries < 0:
            raise ValueError("max_retries cannot be negative")

        self.timeout = timeout
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_retries = max_retries

        self.session = requests.Session()

        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        })

        # Track request timestamps for rate limiting.
        self.request_times = deque()
        self.rate_limit_lock = threading.Lock()

    def _wait_for_rate_limit(self):
        """Allow a maximum number of requests within a time window."""

        while True:
            with self.rate_limit_lock:
                now = time.monotonic()

                while (
                    self.request_times
                    and now - self.request_times[0]
                    >= self.window_seconds
                ):
                    self.request_times.popleft()

                if len(self.request_times) < self.max_requests:
                    self.request_times.append(now)
                    return

                wait_time = (
                    self.window_seconds
                    - (now - self.request_times[0])
                )

            # Release lock before sleeping.
            time.sleep(max(wait_time, 0.1))

    def _retry_delay(self, attempt, response=None):
        """Calculate retry delay using Retry-After or exponential backoff."""

        if response is not None:
            retry_after = response.headers.get("Retry-After")

            if retry_after:
                try:
                    return min(max(float(retry_after), 0), 30)
                except ValueError:
                    try:
                        retry_date = parsedate_to_datetime(retry_after)

                        if retry_date.tzinfo is None:
                            retry_date = retry_date.replace(
                                tzinfo=timezone.utc
                            )

                        seconds = (
                            retry_date - datetime.now(timezone.utc)
                        ).total_seconds()

                        return min(max(seconds, 0), 30)

                    except (TypeError, ValueError, OverflowError):
                        pass

        return min(2 ** attempt, 30)

    def request(self, method, path, **kwargs):
        """Send an HTTP request with safe retry handling."""

        method = method.upper()

        url = f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"

        request_timeout = kwargs.pop("timeout", self.timeout)

        # Only GET requests are automatically retried.
        can_retry = method == "GET"

        for attempt in range(self.max_retries + 1):

            self._wait_for_rate_limit()

            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=request_timeout,
                    **kwargs
                )

                if (
                    can_retry
                    and response.status_code
                    in self.RETRYABLE_STATUS_CODES
                    and attempt < self.max_retries
                ):
                    delay = self._retry_delay(attempt, response)

                    response.close()

                    logger.warning(
    "TMS temporary HTTP error %s. Retrying in %.1f seconds. Attempt %s/%s",
    response.status_code,
    delay,
    attempt + 1,
    self.max_retries
)
                        
                        
                    

                    time.sleep(delay)
                    continue

                response.raise_for_status()
                return response

           
            except requests.exceptions.HTTPError:
                # Do not retry permanent HTTP errors such as 400 or 404.
                raise

            except requests.exceptions.RequestException:
                # Retry connection errors and timeouts for GET only.
                if not can_retry or attempt >= self.max_retries:
                    raise

                delay = self._retry_delay(attempt)

                logger.warning(
                    "TMS connection failed. Retrying in %.1f seconds. Attempt %s/%s",
                    delay,
                    attempt + 1,
                    self.max_retries
                )

                time.sleep(delay)   

                

        raise RuntimeError("TMS request failed unexpectedly.")

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    
    def post(self, path, *, idempotency_key, **kwargs):
        """Send a POST request with a mandatory idempotency key."""
        if not idempotency_key or not idempotency_key.strip():
            raise ValueError("A non-empty idempotency_key is required.")

        headers = dict(kwargs.pop("headers", {}) or {})
        headers["Idempotency-Key"] = idempotency_key

        return self.request(
            "POST",
            path,
            headers=headers,
            **kwargs
        )

    def patch(self, path, *, idempotency_key, **kwargs):
        """Send a PATCH request with a mandatory idempotency key."""
        if not idempotency_key or not idempotency_key.strip():
            raise ValueError("A non-empty idempotency_key is required.")

        headers = dict(kwargs.pop("headers", {}) or {})
        headers["Idempotency-Key"] = idempotency_key

        return self.request(
            "PATCH",
            path,
            headers=headers,
            **kwargs
        )


    
    def get_all_pages(self, path, params=None):
        """Fetch all pages safely using the TMS next_page field."""

        all_records = []
        current_params = dict(params or {})

        current_params.setdefault("page", 1)
        current_params.setdefault("per_page", 10)

        visited_pages = set()

        while True:
            current_page = current_params["page"]

            if (
                not isinstance(current_page, int)
                or isinstance(current_page, bool)
                or current_page < 1
            ):
                raise ValueError("Invalid page number received.")

            if current_page in visited_pages:
                raise ValueError(
                    f"Pagination loop detected at page {current_page}."
                )

            visited_pages.add(current_page)

            response = self.get(
                path,
                params=current_params
            )

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Unexpected TMS response format.")

            records = data.get("data", [])

            if not isinstance(records, list):
                raise ValueError("TMS data field is not a list.")

            all_records.extend(records)

            print(
                f"Fetched page {current_page}: "
                f"{len(records)} records"
            )

            next_page = data.get("next_page")

            if next_page is None:
                break

            if (
                not isinstance(next_page, int)
                or isinstance(next_page, bool)
                or next_page < 1
            ):
                raise ValueError("Invalid next_page value received.")

            if next_page in visited_pages:
                raise ValueError(
                    f"Pagination loop detected at page {next_page}."
                )

            current_params["page"] = next_page

        return all_records

    def get_shipment(self, awb):
        """Fetch shipment details and timeline."""
        return self.get(
            f"/v1/shipments/{quote(awb, safe='')}"
        )

    def check_pincode(self, pincode):
        """Check pincode serviceability."""
        return self.get(
            f"/v1/pincodes/{quote(pincode, safe='')}"
        )

    def schedule_reattempt(
        self,
        awb,
        date,
        slot,
        note,
        idempotency_key
    ):
        """Schedule a delivery reattempt."""
        return self.post(
            f"/v1/shipments/{quote(awb, safe='')}/reattempt",
            idempotency_key=idempotency_key,
            json={
                "date": date,
                "slot": slot,
                "note": note
            }
        )

    def update_address(
        self,
        awb,
        line1,
        landmark,
        city,
        pincode,
        idempotency_key
    ):
        """Update shipment delivery address."""
        return self.post(
            f"/v1/shipments/{quote(awb, safe='')}/address",
            idempotency_key=idempotency_key,
            json={
                "line1": line1,
                "landmark": landmark,
                "city": city,
                "pincode": pincode
            }
        )

    def switch_to_prepaid(self, awb, idempotency_key):
        """Switch shipment payment mode to prepaid."""
        return self.post(
            f"/v1/shipments/{quote(awb, safe='')}/payment-mode",
            idempotency_key=idempotency_key,
            json={"mode": "prepaid"}
        )

    def confirm_rto(self, awb, reason, idempotency_key):
        """Confirm return to origin."""
        return self.post(
            f"/v1/shipments/{quote(awb, safe='')}/rto",
            idempotency_key=idempotency_key,
            json={"reason": reason}
        )

    def opt_out(self, awb, idempotency_key):
        """Register customer messaging opt-out."""
        return self.post(
            f"/v1/shipments/{quote(awb, safe='')}/opt-out",
            idempotency_key=idempotency_key,
            json={}
        )

    def close(self):
        self.session.close()
