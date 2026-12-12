"""Shared helper for state open-data portals that run on Socrata (CO, CT)."""
import os
import time

import requests

APP_TOKEN = os.environ.get("SOCRATA_APP_TOKEN", "")  # optional; raises rate limits


def query(domain: str, dataset: str, where: str, order: str, page: int = 5000) -> list[dict]:
    url = f"https://{domain}/resource/{dataset}.json"
    headers = {"X-App-Token": APP_TOKEN} if APP_TOKEN else {}
    rows, offset = [], 0
    while True:
        params = {"$where": where, "$order": order, "$limit": page, "$offset": offset}
        for attempt in range(4):
            r = requests.get(url, params=params, headers=headers, timeout=60)
            if r.status_code < 500 and r.status_code != 429:
                break
            time.sleep(5 * (attempt + 1))
        r.raise_for_status()
        batch = r.json()
        rows.extend(batch)
        if len(batch) < page:
            return rows
        offset += page


def day_range(day: str) -> tuple[str, str]:
    return f"{day}T00:00:00", f"{day}T23:59:59"
