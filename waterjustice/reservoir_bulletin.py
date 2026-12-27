from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from typing import Callable

import requests


SOURCE_ID = "tn-agriculture-reservoir-bulletin"
SOURCE_URL = "https://tnagriculture.in/people_app/more/reservoir/en/"


class ReservoirBulletinError(RuntimeError):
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
        CREATE TABLE IF NOT EXISTS reservoir_bulletin_observations (
            identity TEXT PRIMARY KEY,
            source_id TEXT NOT NULL,
            source_url TEXT NOT NULL,
            reservoir_name TEXT NOT NULL,
            source_date TEXT NOT NULL,
            full_depth_feet REAL NOT NULL,
            level_feet REAL,
            inflow_cusecs REAL,
            outflow_cusecs REAL,
            retrieval_time_utc TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reservoir_bulletin_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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


def _number(text: str) -> float | None:
    text = unescape(text).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError as exc:
        raise ReservoirBulletinError(f"Invalid reservoir numeric value: {text}") from exc


def parse_bulletin(html: str) -> tuple[str, list[dict]]:
    date_match = re.search(r"As On Date:</span>\s*<span[^>]*>\s*([0-9]{2}-[0-9]{2}-[0-9]{4})", html, re.I)
    if not date_match:
        date_match = re.search(r"As On Date:.*?([0-9]{2}-[0-9]{2}-[0-9]{4})", html, re.I | re.S)
    if not date_match:
        raise ReservoirBulletinError("Reservoir bulletin source date not found.")
    source_date = datetime.strptime(date_match.group(1), "%d-%m-%Y").date().isoformat()
    records = []
    cards = re.findall(
        r"<h4[^>]*>(.*?)</h4>\s*.*?<div\s+class=['\"]cover['\"]>(.*?)</div>\s*</div>",
        html,
        re.I | re.S,
    )
    for name_html, cover_html in cards:
        name = re.sub(r"<[^>]+>", "", unescape(name_html)).strip()
        if name.upper() not in {"METTUR", "BHAVANISAGAR"}:
            continue
        lis = re.findall(r"<li[^>]*>(.*?)</li>", cover_html, re.I | re.S)
        lis = [re.sub(r"<[^>]+>", "", unescape(item)).strip() for item in lis]
        # Labels, units and values are emitted as three consecutive lists.
        values = lis[-4:]
        if len(values) != 4:
            raise ReservoirBulletinError(f"Reservoir values missing for {name}.")
        records.append({
            "reservoir_name": name,
            "full_depth_feet": _number(values[0]),
            "level_feet": _number(values[1]),
            "inflow_cusecs": _number(values[2]),
            "outflow_cusecs": _number(values[3]),
        })
    if len(records) != 2:
        raise ReservoirBulletinError("Mettur or Bhavani Sagar record missing.")
    return source_date, records


def fetch(url: str = SOURCE_URL, get: Callable | None = None, timeout: float = 30,
          attempts: int = 3) -> str:
    get = get or requests.get
    last_error = None
    for attempt in range(attempts):
        try:
            response = get(url, timeout=timeout)
            response.raise_for_status()
            return response.text
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(min(0.25 * (2 ** attempt), 1.0))
    raise ReservoirBulletinError(f"Reservoir bulletin request failed: {last_error}") from last_error


def ingest(db_path: str | Path | None = None, url: str = SOURCE_URL,
           get: Callable | None = None) -> dict:
    started = datetime.now(timezone.utc)
    html = fetch(url, get=get)
    source_date, records = parse_bulletin(html)
    conn = connect(db_path)
    cur = conn.execute(
        "INSERT INTO reservoir_bulletin_runs(started_at_utc,status) VALUES (?, 'RUNNING')",
        (utc_iso(started),),
    )
    run_id = cur.lastrowid
    conn.commit()
    inserted = 0
    try:
        for record in records:
            raw = f"{SOURCE_ID}|{record['reservoir_name'].upper()}|{source_date}"
            identity = hashlib.sha256(raw.encode()).hexdigest()
            result = conn.execute(
                """
                INSERT OR IGNORE INTO reservoir_bulletin_observations
                (identity,source_id,source_url,reservoir_name,source_date,
                 full_depth_feet,level_feet,inflow_cusecs,outflow_cusecs,retrieval_time_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (identity, SOURCE_ID, url, record["reservoir_name"].upper(), source_date,
                 record["full_depth_feet"], record["level_feet"], record["inflow_cusecs"],
                 record["outflow_cusecs"], utc_iso(datetime.now(timezone.utc))),
            )
            inserted += result.rowcount
        conn.execute(
            "UPDATE reservoir_bulletin_runs SET completed_at_utc=?,status='SUCCESS',records_seen=?,records_inserted=? WHERE id=?",
            (utc_iso(datetime.now(timezone.utc)), len(records), inserted, run_id),
        )
        conn.commit()
        return {"source_id": SOURCE_ID, "source_url": url, "source_date": source_date,
                "records_seen": len(records), "records_inserted": inserted,
                "records": records, "retrieval_time": utc_iso(datetime.now(timezone.utc))}
    except Exception as exc:
        conn.execute(
            "UPDATE reservoir_bulletin_runs SET completed_at_utc=?,status='FAILED',records_seen=?,error=? WHERE id=?",
            (utc_iso(datetime.now(timezone.utc)), len(records), str(exc), run_id),
        )
        conn.commit()
        raise
    finally:
        conn.close()
