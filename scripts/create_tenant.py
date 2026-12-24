
import json
from pathlib import Path

import requests

BASE_URL = "https://d2fx6o52qv8n2b.cloudfront.net"

SECRET_FIELDS = {
    "apikey",
    "tmsapikey",
    "key",
    "token",
    "accesstoken",
}


def find_api_key(data):
    """Find an API key in the tenant creation response."""
    if isinstance(data, dict):
        for field, value in data.items():
            normalized = field.lower().replace("_", "").replace("-", "")

            if normalized in SECRET_FIELDS and isinstance(value, str):
                if value.strip():
                    return value.strip()

        for value in data.values():
            result = find_api_key(value)
            if result:
                return result

    elif isinstance(data, list):
        for item in data:
            result = find_api_key(item)
            if result:
                return result

    return None


def hide_secrets(data):
    """Mask secret values before displaying the response."""
    if isinstance(data, dict):
        safe_data = {}

        for field, value in data.items():
            normalized = field.lower().replace("_", "").replace("-", "")

            if any(word in normalized for word in ("key", "token", "secret")):
                safe_data[field] = "[HIDDEN]"
            else:
                safe_data[field] = hide_secrets(value)

        return safe_data

    if isinstance(data, list):
        return [hide_secrets(item) for item in data]

    return data


def create_tenant():
    env_file = Path(".env")

    if env_file.exists():
        print("A .env file already exists.")
        print("Stopping to avoid creating another tenant accidentally.")
        return

    url = f"{BASE_URL}/v1/sandbox/tenants"

    payload = {
        "name": "dellivery-ndr-rescue-dev"
    }

    try:
        response = requests.post(
            url,
            json=payload,
            timeout=30
        )

        response.raise_for_status()
        result = response.json()

        print("\nTenant creation response:")
        print(json.dumps(hide_secrets(result), indent=4))

        api_key = find_api_key(result)

        if not api_key:
            print("\nAPI key field was not recognized.")
            print("Do not run this script again.")
            print("We will inspect the response structure first.")
            return

        env_file.write_text(
            f"TMS_BASE_URL={BASE_URL}\n"
            f"TMS_API_KEY={api_key}\n",
            encoding="utf-8"
        )

        print("\nSUCCESS: Tenant created!")
        print("API key saved securely in your local .env file.")
        print("Do not share your .env file or API key.")

    except requests.exceptions.HTTPError as error:
        print(f"HTTP error: {error}")
        print("Check the status code before taking further action.")

    except requests.exceptions.RequestException as error:
        print(f"Connection error: {error}")
        print("Do not immediately rerun: the server may have processed the request.")

    except ValueError:
        print("The server response was not valid JSON.")
        print("Do not rerun until we inspect the response.")


if __name__ == "__main__":
    create_tenant()
