
import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("TMS_BASE_URL")
API_KEY = os.getenv("TMS_API_KEY")


def fetch_page(page_number):

    url = f"{BASE_URL.rstrip('/')}/v1/ndr"

    headers = {
        "Authorization": f"Bearer {API_KEY}"
    }

    params = {
        "status": "open",
        "page": page_number,
        "per_page": 10
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def test_pagination():

    if not BASE_URL or not API_KEY:
        print("Credentials missing in .env")
        return

    try:
        print("Fetching first page...")

        first_page = fetch_page(1)

        events = first_page.get("data", [])
        next_page = first_page.get("next_page")

        print("\nPage:", first_page.get("page"))
        print("Records:", len(events))
        print("Total records:", first_page.get("total"))
        print("Next page:", next_page)

        if next_page is None:
            print("\nNo more pages available.")
            return

        print("\nFetching next page...")

        second_page = fetch_page(next_page)

        print("Page:", second_page.get("page"))
        print("Records:", len(second_page.get("data", [])))
        print("Next page:", second_page.get("next_page"))

        print("\nPagination test successful!")

    except requests.exceptions.RequestException as error:
        print("\nAPI request failed:", error)

    except (ValueError, TypeError, AttributeError) as error:
        print("\nResponse processing failed:", error)


if __name__ == "__main__":
    test_pagination()
