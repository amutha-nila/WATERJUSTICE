from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import requests


SOURCE_ID = "imd-api"
DEFAULT_BASE_URL = "https://api.imd.gov.in"
SOURCE_TZ = "Asia/Kolkata"


class IMDConfigurationError(RuntimeError):
    pass


class IMDError(RuntimeError):
    pass


def default_db_path() -> Path:
    return Path(os.getenv("WATERJUSTICE_DB", "data/nwdp/waterjustice.sqlite3"))


def utc_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or default_db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS imd_observations (
            identity TEXT PRIMARY KEY,
            source_id TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            district TEXT,
            station_id TEXT,
            station_name TEXT,
            latitude REAL,
            longitude REAL,
            observation_time_utc TEXT NOT NULL,
            source_timezone TEXT NOT NULL,
            variable TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            retrieval_time_utc TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS imd_ingestion_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            started_at_utc TEXT NOT NULL,
            completed_at_utc TEXT,
            status TEXT NOT NULL,
            records_seen INTEGER NOT NULL DEFAULT 0,
            records_inserted INTEGER NOT NULL DEFAULT 0,
            error TEXT
        );
        """
    )
    return conn


class IMDClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        bearer_token: str | None = None,
        session: Callable | None = None,
        timeout: float = 30,
        max_attempts: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("IMD_API_KEY")
        self.bearer_token = bearer_token if bearer_token is not None else os.getenv("IMD_BEARER_TOKEN")
        self.session = session or requests.Session()
        self.timeout = timeout
        self.max_attempts = max_attempts

    def missing_credentials(self) -> bool:
        return not (self.api_key or self.bearer_token)

    def headers(self) -> dict:
        headers = {"Accept": "application/json"}
        if self.bearer_token:
            headers["Authorization"] = f"Bearer {self.bearer_token}"
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    def get(self, endpoint: str, params: dict | None = None) -> requests.Response:
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint
        url = f"{self.base_url}{endpoint}"
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            try:
                response = self.session.get(url, headers=self.headers(), params=params, timeout=self.timeout)
                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else 0.25 * (2 ** attempt)
                    if attempt + 1 < self.max_attempts:
                        time.sleep(min(delay, 1.0))
                        continue
                if response.status_code in (401, 403):
                    raise IMDConfigurationError(
                        f"IMD authentication/access denied (HTTP {response.status_code})."
                    )
                if response.status_code >= 500:
                    if attempt + 1 < self.max_attempts:
                        time.sleep(0.25 * (2 ** attempt))
                        continue
                    raise IMDError(f"IMD server error (HTTP {response.status_code}).")
                if response.status_code >= 400:
                    raise IMDError(f"IMD HTTP error {response.status_code}.")
                return response
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
                if attempt + 1 < self.max_attempts:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
        raise IMDError(f"IMD request failed after retries: {last_error}") from last_error


def parse_observation(value: dict) -> dict:
    district = value.get("district") or value.get("District")
    station_id = value.get("station_id") or value.get("Station_Id") or value.get("Station_Code")
    station_name = value.get("station_name") or value.get("Station") or value.get("Station_Name")
    timestamp = value.get("observation_time") or value.get("Date_of_Observation") or value.get("Date")
    rainfall = value.get("rainfall_mm")
    if rainfall is None:
        rainfall = value.get("Last_24_hrs_Rainfall") or value.get("Rainfall")
    unit = value.get("unit") or ("mm" if rainfall is not None else None)
    if district is not None and str(district).strip().lower() != "erode":
        raise IMDError("IMD observation is outside Erode district.")
    if station_name is None and station_id is None:
        raise IMDError("IMD observation lacks station/district identity.")
    if timestamp is None or rainfall is None or unit is None:
        raise IMDError("IMD observation lacks timestamp, rainfall or unit.")
    if str(unit).strip().lower() not in {"mm"}:
        raise IMDError("Unsupported IMD rainfall unit.")
    try:
        numeric = float(rainfall)
        if isinstance(timestamp, str):
            source_time = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        else:
            raise ValueError("timestamp must be a string")
    except (TypeError, ValueError) as exc:
        raise IMDError(f"Invalid IMD observation: {exc}") from exc
    if numeric < 0:
        raise IMDError("Negative rainfall is invalid.")
    if source_time.tzinfo is None:
        raise IMDError("IMD timestamp lacks timezone.")
    return {
        "district": "Erode" if district else None,
        "station_id": str(station_id) if station_id is not None else None,
        "station_name": str(station_name) if station_name is not None else None,
        "observation_time_utc": utc_iso(source_time),
        "source_timezone": "source timestamp",
        "variable": "rainfall",
        "value": numeric,
        "unit": "mm",
    }


def identity(endpoint: str, observation: dict) -> str:
    raw = "|".join([
        endpoint,
        observation.get("district") or "",
        observation.get("station_id") or observation.get("station_name") or "",
        observation["observation_time_utc"],
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def freshness_status(now: datetime, newest: datetime | None,
                     recent_hours: float = 24, stale_hours: float = 168) -> str:
    if newest is None:
        return "UNAVAILABLE"
    lag = now.astimezone(timezone.utc) - newest.astimezone(timezone.utc)
    if lag.total_seconds() <= recent_hours * 3600:
        return "LIVE"
    if lag.total_seconds() <= stale_hours * 3600:
        return "RECENT"
    return "STALE"


def observations(db_path: str | Path | None = None, limit: int = 100) -> list[dict]:
    conn = connect(db_path)
    try:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM imd_observations ORDER BY observation_time_utc DESC LIMIT ?",
            (max(1, min(limit, 1000)),),
        )]
    finally:
        conn.close()


def status(db_path: str | Path | None = None) -> dict:
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT MAX(observation_time_utc) AS newest FROM imd_observations").fetchone()
        newest = row["newest"]
        newest_dt = datetime.fromisoformat(newest.replace("Z", "+00:00")) if newest else None
        count = conn.execute("SELECT COUNT(*) FROM imd_observations").fetchone()[0]
        now = datetime.now(timezone.utc)
        return {
            "source_id": SOURCE_ID,
            "access_status": "BLOCKED" if not os.getenv("IMD_API_KEY") and not os.getenv("IMD_BEARER_TOKEN") else "CONFIGURED",
            "newest_observation": newest,
            "retrieval_time": utc_iso(now),
            "record_count": count,
            "status": freshness_status(now, newest_dt) if newest_dt else "UNAVAILABLE",
        }
    finally:
        conn.close()
