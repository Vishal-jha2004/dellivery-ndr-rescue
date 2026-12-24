
import json
import os

import requests
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()

BASE_URL = os.getenv("TMS_BASE_URL")
API_KEY = os.getenv("TMS_API_KEY")


def describe_structure(data):
    """Show response structure without exposing customer information."""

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


def fetch_ndr_events():
    if not BASE_URL or not API_KEY:
        print("ERROR: TMS credentials not found in .env")
        return

    url = f"{BASE_URL.rstrip('/')}/v1/ndr"

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }

    params = {
        "status": "open",
        "page": 1,
        "per_page": 10
    }

    try:
        print("Connecting to Dellivery TMS...")

        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30
        )

        print("HTTP Status:", response.status_code)

        response.raise_for_status()

        data = response.json()

        print("\nAPI connection successful!")
        print("\nResponse structure (customer values hidden):")

        print(
            json.dumps(
                describe_structure(data),
                indent=4
            )
        )

    except requests.exceptions.HTTPError as error:
        print("HTTP Error:", error)
        print("Check authentication, endpoint and status code.")

    except requests.exceptions.RequestException as error:
        print("Connection Error:", error)

    except ValueError:
        print("The API did not return valid JSON.")


if __name__ == "__main__":
    fetch_ndr_events()
