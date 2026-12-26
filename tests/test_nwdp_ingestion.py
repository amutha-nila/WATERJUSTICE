import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from waterjustice.nwdp_telemetry import (
    NWDPError, freshness_status, ingest, normalize_record, observations,
)


RECORD = {
    "Station": "Bhavanisagar Dam",
    "Agency": "Tamil Nadu SW GW",
    "State": "Tamil Nadu",
    "District": "Erode",
    "Latitude": "11.47333333",
    "Longitude": "77.13027778",
    "Data Acquisition Time": "21-12-2026 21:00",
    "Telemetry Hourly Rainfall (mm)": "0.5",
}


class Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_normalize_and_reject_malformed():
    normalized = normalize_record(RECORD)
    assert normalized["unit"] == "mm"
    assert normalized["source_timezone"] == "Asia/Kolkata"
    assert normalized["observation_time_utc"].endswith("Z")
    bad = dict(RECORD)
    bad["Telemetry Hourly Rainfall (mm)"] = "-1"
    try:
        normalize_record(bad)
        assert False
    except NWDPError:
        pass


def test_ingestion_paginates_deduplicates_and_persists(tmp_path):
    db = tmp_path / "nested" / "waterjustice.sqlite3"
    calls = []

    def get(url, timeout):
        calls.append(url)
        offset = int(url.split("offset=")[-1].split("&")[0]) if "offset=" in url else 0
        if offset == 0:
            records = [RECORD, dict(RECORD)]
        else:
            records = [{**RECORD, "Data Acquisition Time": "22-12-2026 01:00"}]
        return Response({"success": True, "result": {"total": 3, "records": records}})

    first = ingest(db, page_size=2, get=get)
    assert first["record_count"] == 2
    assert len(calls) == 2
    second = ingest(db, page_size=2, get=get)
    assert second["record_count"] == 2
    rows = observations(db, limit=10)
    assert len(rows) == 2
    reopened = sqlite3.connect(db)
    reopened.execute("SELECT 1").fetchone()
    reopened.close()


def test_partial_failure_is_reported(tmp_path):
    db = tmp_path / "waterjustice.sqlite3"

    def get(url, timeout):
        return Response({"success": False})

    try:
        ingest(db, get=get)
        assert False
    except NWDPError:
        pass


def test_empty_and_stale_status(tmp_path):
    db = tmp_path / "waterjustice.sqlite3"
    empty = freshness_status(__import__("datetime").datetime(2026, 12, 26, tzinfo=__import__("datetime").timezone.utc), None)
    assert empty == "UNAVAILABLE"
    stale = freshness_status(
        __import__("datetime").datetime(2026, 12, 26, tzinfo=__import__("datetime").timezone.utc),
        __import__("datetime").datetime(2026, 12, 18, tzinfo=__import__("datetime").timezone.utc),
    )
    assert stale == "STALE"
