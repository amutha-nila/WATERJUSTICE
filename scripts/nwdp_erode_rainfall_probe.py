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
DEFAULT_RESOURCE_ID = "973b5220-5327-4a90-a276-2ce0904f5674"
REQUIRED_FIELDS = {
    "Station Code",
    "Station Name",
    "State",
    "District",
    "latitude",
    "longitude",
    "Data Acquisition Time",
    "Rainfall (mm)",
}


class NWDPProbeError(RuntimeError):
    pass


def datastore_search(
    ckan_url: str,
    resource_id: str,
    district: str,
    limit: int,
    offset: int = 0,
    get: Callable[..., requests.Response] | None = None,
    timeout: float = 30,
) -> dict:
    get = get or requests.get
    params = {
        "resource_id": resource_id,
        "filters": json.dumps({"District": district}),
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
            if not payload.get("success") or "result" not in payload:
                raise NWDPProbeError("NWDP CKAN datastore returned unsuccessful response.")
            return payload["result"]
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(0.25 * (2 ** attempt))
    raise NWDPProbeError(f"NWDP request failed after retries: {last_error}") from last_error


def validate_records(records: list[dict], district: str) -> list[dict]:
    valid = []
    for record in records:
        missing = REQUIRED_FIELDS - set(record)
        if missing:
            raise NWDPProbeError(f"NWDP response missing fields: {sorted(missing)}")
        if record.get("District") != district:
            continue
        if record.get("State") != "Tamil Nadu":
            raise NWDPProbeError("Record is not identified as Tamil Nadu.")
        try:
            timestamp = datetime.strptime(record["Data Acquisition Time"], "%Y-%m-%d %H:%M:%S")
            float(record["latitude"])
            float(record["longitude"])
            float(record["Rainfall (mm)"])
        except (TypeError, ValueError) as exc:
            raise NWDPProbeError(f"NWDP record failed type/timestamp validation: {exc}") from exc
        valid.append({**record, "_parsed_observation_time": timestamp.isoformat()})
    return valid


def probe_latest(ckan_url: str, resource_id: str, district: str, limit: int,
                 get: Callable[..., requests.Response] | None = None) -> dict:
    count_result = datastore_search(ckan_url, resource_id, district, 0, get=get)
    total = int(count_result["total"])
    offset = max(0, total - limit)
    result = datastore_search(ckan_url, resource_id, district, limit, offset, get=get)
    records = validate_records(result.get("records", []), district)
    timestamps = [datetime.fromisoformat(r["_parsed_observation_time"]) for r in records]
    latest = max(timestamps).isoformat() if timestamps else None
    return {
        "source": "NWDP/NWIC CKAN datastore",
        "official_url": f"{ckan_url.rstrip('/')}/en/dataset/rainfall-manual-daily-tamilnadu",
        "resource_id": resource_id,
        "district": district,
        "retrieved_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "matching_records": int(total),
        "returned_records": len(records),
        "latest_observation": latest,
        "classification": "PERIODIC/HISTORICAL_STALE" if latest else "UNAVAILABLE",
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Erode rainfall probe for official NWDP/NWIC CKAN.")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.limit < 1 or args.limit > 100:
        parser.error("--limit must be from 1 to 100")
    ckan_url = os.getenv("NWDP_CKAN_URL", DEFAULT_CKAN_URL)
    resource_id = os.getenv("NWDP_TAMIL_NADU_RAINFALL_RESOURCE_ID", DEFAULT_RESOURCE_ID)
    print(json.dumps(probe_latest(ckan_url, resource_id, "Erode", args.limit), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
