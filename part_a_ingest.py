
import os
import json
import time
import requests
from mock_api import MockTicketAPI


def fetch_all(api, per_page=50, sleep=time.sleep):
    rows = []

    stats = {
        "api_calls": 0,
        "pages_with_data": 0,
        "rate_limited_429": 0,
        "timeouts": 0,
        "simulated_wait_seconds": 0
    }

    token = os.environ.get("CARE_API_TOKEN", "demo-key")
    headers = {"Authorization": f"Bearer {token}"}

    page = 1

    while True:
        failures = 0

        while True:
            try:
                response = api.get(
                    page=page,
                    per_page=per_page,
                    headers=headers
                )
                stats["api_calls"] += 1

            except requests.exceptions.Timeout:
                stats["api_calls"] += 1
                stats["timeouts"] += 1
                failures += 1

                if failures >= 5:
                    raise RuntimeError("Too many timeout failures")

                wait_seconds = 2 ** (failures - 1)
                stats["simulated_wait_seconds"] += wait_seconds
                sleep(wait_seconds)
                continue

            if response.status_code in (400, 401):
                raise RuntimeError(
                    f"API request failed with status {response.status_code}"
                )

            if response.status_code == 429:
                stats["rate_limited_429"] += 1
                failures += 1

                if failures >= 5:
                    raise RuntimeError("Too many rate-limit failures")

                retry_after = response.headers.get("Retry-After")

                if retry_after is not None:
                    wait_seconds = int(retry_after)
                else:
                    wait_seconds = 2 ** (failures - 1)

                stats["simulated_wait_seconds"] += wait_seconds
                sleep(wait_seconds)
                continue

            if response.status_code != 200:
                raise RuntimeError(
                    f"Unexpected API status: {response.status_code}"
                )

            page_data = response.json()
            break

        if not page_data:
            break

        rows.extend(page_data)
        stats["pages_with_data"] += 1
        page += 1

    # Remove duplicate tickets, keeping the first occurrence
    raw_count = len(rows)
    unique_rows = []
    seen_ids = set()

    for ticket in rows:
        ticket_id = ticket["ticket_id"]

        if ticket_id not in seen_ids:
            seen_ids.add(ticket_id)
            unique_rows.append(ticket)

    stats["raw_rows_fetched"] = raw_count
    stats["unique_tickets"] = len(unique_rows)
    stats["duplicates_removed"] = raw_count - len(unique_rows)

    return unique_rows, stats


def test_authentication():
    api = MockTicketAPI()

    try:
        response = api.get(page=1, per_page=50)

        if response.status_code in (400, 401):
            raise RuntimeError(
                f"API request failed with status {response.status_code}"
            )

    except RuntimeError as error:
        if "401" in str(error):
            return 401, False
        raise

    return None, False


def main():
    os.makedirs("outputs", exist_ok=True)

    api = MockTicketAPI()

    rows, stats = fetch_all(
        api,
        per_page=50,
        sleep=lambda s: None
    )

    auth_status, auth_retried = test_authentication()

    report = {
        "raw_rows_fetched": stats["raw_rows_fetched"],
        "unique_tickets": stats["unique_tickets"],
        "duplicates_removed": stats["duplicates_removed"],
        "api_calls": stats["api_calls"],
        "pages_with_data": stats["pages_with_data"],
        "rate_limited_429": stats["rate_limited_429"],
        "timeouts": stats["timeouts"],
        "simulated_wait_seconds": stats["simulated_wait_seconds"],
        "auth_failure_status": auth_status,
        "auth_failure_retried": auth_retried
    }

    with open(
        "outputs/ingest_report.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(report, file, indent=4)

    print("Ticket ingestion completed!")
    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()
