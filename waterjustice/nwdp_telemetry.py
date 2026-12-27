from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests


SOURCE_ID = "nwdp-tamil-nadu-telemetry-rainfall"
DEFAULT_RESOURCE_ID = "21b02519-f3d3-409d-a091-94332d848a8e"
DEFAULT_CKAN_URL = "https://nwdp.nwic.gov.in"
DISTRICT = "Erode"
SOURCE_TZ = "Asia/Kolkata"
VALUE_FIELD = "Telemetry Hourly Rainfall (mm)"
REQUIRED_FIELDS = {
    "Station", "Agency", "State", "District", "Latitude", "Longitude",
    "Data Acquisition Time", VALUE_FIELD,
}


class NWDPError(RuntimeError):
    pass


def default_db_path() -> Path:
    return Path(os.getenv("WATERJUSTICE_DB", "data/nwdp/waterjustice.sqlite3"))


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or default_db_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS nwdp_telemetry_observations (
            identity TEXT PRIMARY KEY,
            source_id TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            station_id TEXT NOT NULL,
            station_name TEXT NOT NULL,
            district TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            observation_time_utc TEXT NOT NULL,
            source_timezone TEXT NOT NULL,
            source_observation_time TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            retrieval_time_utc TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS nwdp_ingestion_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            started_at_utc TEXT NOT NULL,
            completed_at_utc TEXT,
            status TEXT NOT NULL,
            pages INTEGER NOT NULL DEFAULT 0,
            records_seen INTEGER NOT NULL DEFAULT 0,
            records_inserted INTEGER NOT NULL DEFAULT 0,
            error TEXT
        );
        """
    )
    run_columns = {row["name"] for row in conn.execute("PRAGMA table_info(nwdp_ingestion_runs)")}
    if "records_rejected" not in run_columns:
        conn.execute("ALTER TABLE nwdp_ingestion_runs ADD COLUMN records_rejected INTEGER NOT NULL DEFAULT 0")
    if "records_duplicate" not in run_columns:
        conn.execute("ALTER TABLE nwdp_ingestion_runs ADD COLUMN records_duplicate INTEGER NOT NULL DEFAULT 0")
    conn.commit()
    return conn


def parse_source_time(value: str) -> datetime:
    naive = datetime.strptime(value, "%d-%m-%Y %H:%M")
    return naive.replace(tzinfo=ZoneInfo(SOURCE_TZ))


def utc_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def identity(source_id: str, resource_id: str, station: str, observation_utc: str) -> str:
    raw = f"{source_id}|{resource_id}|{station}|{observation_utc}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def search_page(
    ckan_url: str,
    resource_id: str,
    district: str,
    limit: int,
    offset: int,
    get: Callable | None = None,
    timeout: float = 30,
    attempts: int = 3,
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
    for attempt in range(attempts):
        try:
            response = get(url, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("success") or "result" not in payload:
                raise NWDPError("NWDP CKAN returned unsuccessful response.")
            return payload["result"]
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(min(0.25 * (2 ** attempt), 1.0))
    raise NWDPError(f"NWDP request failed after retries: {last_error}") from last_error


def normalize_record(record: dict) -> dict:
    missing = REQUIRED_FIELDS - set(record)
    if missing:
        raise NWDPError(f"NWDP response missing fields: {sorted(missing)}")
    if record["District"] != DISTRICT or record["State"] != "Tamil Nadu":
        raise NWDPError("Record failed Erode/Tamil Nadu identity validation.")
    try:
        source_time = parse_source_time(record["Data Acquisition Time"])
        lat = float(record["Latitude"])
        lon = float(record["Longitude"])
        value = float(record[VALUE_FIELD])
    except (TypeError, ValueError) as exc:
        raise NWDPError(f"Invalid NWDP record: {exc}") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise NWDPError("NWDP station coordinates are out of range.")
    if value < 0:
        raise NWDPError("Negative rainfall is invalid.")
    station = str(record["Station"]).strip()
    if not station:
        raise NWDPError("NWDP station name is empty.")
    observation_utc = utc_iso(source_time)
    station_id = f"name:{station}"
    return {
        "station_id": station_id,
        "station_name": station,
        "district": DISTRICT,
        "latitude": lat,
        "longitude": lon,
        "observation_time_utc": observation_utc,
        "source_timezone": SOURCE_TZ,
        "source_observation_time": record["Data Acquisition Time"],
        "value": value,
        "unit": "mm",
    }


def freshness_status(now: datetime, newest_observation: datetime | None,
                     recent_hours: float = 24, stale_hours: float = 168) -> str:
    if newest_observation is None:
        return "UNAVAILABLE"
    lag = now.astimezone(timezone.utc) - newest_observation.astimezone(timezone.utc)
    if lag <= timedelta(hours=recent_hours):
        return "LIVE"
    if lag <= timedelta(hours=stale_hours):
        return "RECENT"
    return "STALE"


def ingest(
    db_path: str | Path | None = None,
    ckan_url: str = DEFAULT_CKAN_URL,
    resource_id: str = DEFAULT_RESOURCE_ID,
    page_size: int = 100,
    get: Callable | None = None,
) -> dict:
    if page_size < 1 or page_size > 100:
        raise ValueError("page_size must be from 1 to 100")
    started = datetime.now(timezone.utc)
    conn = connect(db_path)
    cur = conn.execute(
        "INSERT INTO nwdp_ingestion_runs(source_id, resource_id, started_at_utc, status) VALUES (?, ?, ?, 'RUNNING')",
        (SOURCE_ID, resource_id, utc_iso(started)),
    )
    run_id = cur.lastrowid
    conn.commit()
    pages = seen = inserted = rejected = duplicates = 0
    try:
        offset = 0
        while True:
            page = search_page(ckan_url, resource_id, DISTRICT, page_size, offset, get)
            pages += 1
            records = page.get("records", [])
            if not records:
                break
            for record in records:
                seen += 1
                try:
                    normalized = normalize_record(record)
                except NWDPError:
                    rejected += 1
                    continue
                observation = normalized["observation_time_utc"]
                dedup = identity(SOURCE_ID, resource_id, normalized["station_id"], observation)
                retrieval = utc_iso(datetime.now(timezone.utc))
                exists = conn.execute(
                    "SELECT 1 FROM nwdp_telemetry_observations WHERE identity=?",
                    (dedup,),
                ).fetchone()
                if exists:
                    duplicates += 1
                    continue
                result = conn.execute(
                    """
                    INSERT OR IGNORE INTO nwdp_telemetry_observations
                    (identity, source_id, resource_id, station_id, station_name, district, latitude, longitude,
                     observation_time_utc, source_timezone, source_observation_time, value, unit, retrieval_time_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (dedup, SOURCE_ID, resource_id, normalized["station_id"], normalized["station_name"],
                     normalized["district"], normalized["latitude"], normalized["longitude"],
                     observation, normalized["source_timezone"], normalized["source_observation_time"],
                     normalized["value"], normalized["unit"], retrieval),
                )
                inserted += result.rowcount
            offset += len(records)
            total = int(page.get("total", offset))
            if offset >= total:
                break
        conn.execute(
            "UPDATE nwdp_ingestion_runs SET completed_at_utc=?, status='SUCCESS', pages=?, records_seen=?, records_inserted=?, records_rejected=?, records_duplicate=? WHERE id=?",
            (utc_iso(datetime.now(timezone.utc)), pages, seen, inserted, rejected, duplicates, run_id),
        )
        conn.commit()
        result = freshness(db_path)
        result.update({
            "records_seen": seen,
            "records_inserted": inserted,
            "records_rejected": rejected,
            "records_duplicate": duplicates,
            "pages": pages,
        })
        return result
    except Exception as exc:
        conn.execute(
            "UPDATE nwdp_ingestion_runs SET completed_at_utc=?, status='FAILED', pages=?, records_seen=?, records_inserted=?, records_rejected=?, records_duplicate=?, error=? WHERE id=?",
            (utc_iso(datetime.now(timezone.utc)), pages, seen, inserted, rejected, duplicates, str(exc), run_id),
        )
        conn.commit()
        raise NWDPError(str(exc)) from exc
    finally:
        conn.close()


def freshness(db_path: str | Path | None = None) -> dict:
    conn = connect(db_path)
    try:
        count = conn.execute("SELECT COUNT(*) FROM nwdp_telemetry_observations").fetchone()[0]
        row = conn.execute(
            "SELECT MAX(observation_time_utc) AS newest FROM nwdp_telemetry_observations"
        ).fetchone()
        newest = row["newest"]
        newest_dt = datetime.fromisoformat(newest.replace("Z", "+00:00")) if newest else None
        now = datetime.now(timezone.utc)
        lag_hours = (now - newest_dt).total_seconds() / 3600 if newest_dt else None
        return {
            "source_id": SOURCE_ID,
            "resource_id": DEFAULT_RESOURCE_ID,
            "newest_observation": newest,
            "retrieval_time": utc_iso(now),
            "lag_hours": round(lag_hours, 2) if lag_hours is not None else None,
            "record_count": count,
            "status": freshness_status(now, newest_dt),
        }
    finally:
        conn.close()


def observations(db_path: str | Path | None = None, station: str | None = None, limit: int = 100) -> list[dict]:
    conn = connect(db_path)
    try:
        sql = "SELECT * FROM nwdp_telemetry_observations"
        params: list = []
        if station:
            sql += " WHERE station_name=?"
            params.append(station)
        sql += " ORDER BY observation_time_utc DESC LIMIT ?"
        params.append(max(1, min(limit, 1000)))
        return [dict(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()
