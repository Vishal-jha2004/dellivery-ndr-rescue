
from app.integrations.tms_client import TMSClient


def main():
    client = TMSClient()

    try:
        print("Starting automatic pagination...\n")

        records = client.get_all_pages(
            "/v1/ndr",
            params={
                "status": "open",
                "per_page": 10
            }
        )

        print("\nPagination completed!")
        print("Total records fetched:", len(records))

    finally:
        client.close()


if __name__ == "__main__":
    main()
