from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from typing import Callable
from urllib.parse import urlencode

import requests


DEFAULT_CKAN_URL = "https://nwdp.nwic.gov.in"
DEFAULT_RESOURCE_ID = "21b02519-f3d3-409d-a091-94332d848a8e"
DISTRICT_FIELD = "District"
TIME_FIELD = "Data Acquisition Time"
RAINFALL_FIELD = "Telemetry Hourly Rainfall (mm)"
REQUIRED_FIELDS = {
    "Station",
    "Agency",
    "State",
    DISTRICT_FIELD,
    "Latitude",
    "Longitude",
    TIME_FIELD,
    RAINFALL_FIELD,
}


class NWDPTelemetryError(RuntimeError):
    pass


def search_page(
    ckan_url: str,
    resource_id: str,
    district: str,
    limit: int,
    offset: int,
    get: Callable[..., requests.Response] | None = None,
    timeout: float = 30,
) -> dict:
    get = get or requests.get
    params = {
        "resource_id": resource_id,
        "filters": json.dumps({DISTRICT_FIELD: district}),
        "limit": limit,
        "offset": offset,
    }
    url = f"{ckan_url.rstrip('/')}/api/3/action/datastore_search?{urlencode(params)}"
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            response = get(url, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("success"):
                raise NWDPTelemetryError("NWDP CKAN response was unsuccessful.")
            return payload["result"]
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(0.25 * (2 ** attempt))
    raise NWDPTelemetryError(f"NWDP request failed after retries: {last_error}") from last_error


def parse_observation_time(value: str) -> datetime:
    return datetime.strptime(value, "%d-%m-%Y %H:%M")


def validate_records(records: list[dict], district: str) -> list[dict]:
    valid = []
    for record in records:
        missing = REQUIRED_FIELDS - set(record)
        if missing:
            raise NWDPTelemetryError(f"Response missing fields: {sorted(missing)}")
        if record[DISTRICT_FIELD] != district:
            continue
        if record["State"] != "Tamil Nadu":
            raise NWDPTelemetryError("Record is not identified as Tamil Nadu.")
        try:
            timestamp = parse_observation_time(record[TIME_FIELD])
            float(record["Latitude"])
            float(record["Longitude"])
            rainfall = float(record[RAINFALL_FIELD])
        except (TypeError, ValueError) as exc:
            raise NWDPTelemetryError(f"Invalid telemetry record: {exc}") from exc
        if rainfall < 0:
            raise NWDPTelemetryError("Negative rainfall is invalid.")
        valid.append({**record, "_parsed_observation_time": timestamp.isoformat()})
    return valid


def probe_all(
    ckan_url: str,
    resource_id: str,
    district: str,
    page_size: int = 100,
    get: Callable[..., requests.Response] | None = None,
) -> dict:
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be from 1 to 100")
    first = search_page(ckan_url, resource_id, district, min(page_size, 100), 0, get)
    total = int(first["total"])
    all_records = []
    offset = 0
    while offset < total:
        page = first if offset == 0 else search_page(
            ckan_url, resource_id, district, page_size, offset, get
        )
        all_records.extend(validate_records(page.get("records", []), district))
        offset += page_size
    timestamps = [datetime.fromisoformat(r["_parsed_observation_time"]) for r in all_records]
    latest = max(timestamps).isoformat() if timestamps else None
    stations = sorted({r["Station"] for r in all_records})
    return {
        "source": "NWDP/NWIC CKAN datastore",
        "official_url": f"{ckan_url.rstrip('/')}/en/dataset/rainfall-telemetry-hourly-tamil-nadu-sw-gw",
        "resource_id": resource_id,
        "district": district,
        "retrieved_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "matching_records": total,
        "validated_records": len(all_records),
        "latest_observation": latest,
        "stations": stations,
        "classification": "PERIODIC" if latest and latest[:10] >= "2026-12-26" else "HISTORICAL/STALE",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Erode telemetry rainfall probe.")
    parser.add_argument("--page-size", type=int, default=100)
    args = parser.parse_args()
    ckan_url = os.getenv("NWDP_CKAN_URL", DEFAULT_CKAN_URL)
    resource_id = os.getenv("NWDP_TAMIL_NADU_TELEMETRY_RESOURCE_ID", DEFAULT_RESOURCE_ID)
    print(json.dumps(probe_all(ckan_url, resource_id, "Erode", args.page_size), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
