
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("TMS_BASE_URL")
API_KEY = os.getenv("TMS_API_KEY")


def describe_structure(data):
    """Display JSON structure without revealing personal data."""

    if isinstance(data, dict):
        return {
            key: describe_structure(value)
            for key, value in data.items()
        }

    if isinstance(data, list):
        return {
            "type": "list",
            "count": len(data),
            "item_structure": (
                describe_structure(data[0])
                if data else "empty"
            )
        }

    return type(data).__name__


def fetch_shipment():

    if not BASE_URL or not API_KEY:
        print("ERROR: Credentials missing in .env")
        return

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }

    try:
        # First, fetch NDR records
        ndr_url = f"{BASE_URL.rstrip('/')}/v1/ndr"

        ndr_response = requests.get(
            ndr_url,
            headers=headers,
            params={
                "status": "open",
                "page": 1,
                "per_page": 10
            },
            timeout=30
        )

        ndr_response.raise_for_status()

        ndr_data = ndr_response.json()

        events = ndr_data.get("data", [])

        if not events:
            print("No NDR events found.")
            return

        # Extract AWB from the first NDR
        awb = events[0].get("awb")

        if not awb:
            print("AWB not found in the first NDR.")
            return

        print("NDR fetched successfully.")
        print("Shipment identifier found.")

        # Fetch shipment details
        shipment_url = (
            f"{BASE_URL.rstrip('/')}/v1/shipments/{awb}"
        )

        shipment_response = requests.get(
            shipment_url,
            headers=headers,
            timeout=30
        )

        print("\nShipment HTTP Status:", shipment_response.status_code)

        shipment_response.raise_for_status()

        shipment_data = shipment_response.json()

        print("\nShipment fetched successfully!")

        print("\nShipment response structure:")

        print(
            json.dumps(
                describe_structure(shipment_data),
                indent=4
            )
        )

    except requests.exceptions.HTTPError as error:
        print("HTTP Error:", error)

    except requests.exceptions.RequestException as error:
        print("Connection Error:", error)

    except (ValueError, TypeError, KeyError) as error:
        print("Data processing error:", error)


if __name__ == "__main__":
    fetch_shipment()
