import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from waterjustice.imd import IMDClient, IMDConfigurationError, IMDError, freshness_status, parse_observation


class Response:
    def __init__(self, status=200, payload=None, headers=None):
        self.status_code = status
        self.payload = payload or {}
        self.headers = headers or {}

    def json(self):
        return self.payload


class Session:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def get(self, *args, **kwargs):
        response = self.responses.pop(0)
        self.calls += 1
        return response


def test_parse_valid_erode_observation():
    observation = parse_observation({
        "district": "Erode",
        "station_id": "test-station",
        "station_name": "Test Station",
        "observation_time": "2026-12-26T06:30:00+05:30",
        "rainfall_mm": 2.5,
        "unit": "mm",
    })
    assert observation["district"] == "Erode"
    assert observation["value"] == 2.5
    assert observation["observation_time_utc"] == "2026-12-26T01:00:00Z"


def test_parse_rejects_non_erode_and_wrong_unit():
    try:
        parse_observation({"district": "Chennai", "station_id": "x", "observation_time": "2026-12-26T06:30:00+05:30", "rainfall_mm": 1, "unit": "mm"})
        assert False
    except IMDError:
        pass
    try:
        parse_observation({"district": "Erode", "station_id": "x", "observation_time": "2026-12-26T06:30:00+05:30", "rainfall_mm": 1, "unit": "cm"})
        assert False
    except IMDError:
        pass


def test_401_and_403():
    for status in (401, 403):
        client = IMDClient(session=Session([Response(status)]), max_attempts=1)
        try:
            client.get("/api/v1/test")
            assert False
        except IMDConfigurationError:
            pass


def test_429_retries():
    session = Session([Response(429, headers={"Retry-After": "0"}), Response(200, payload={"ok": True})])
    client = IMDClient(session=session, max_attempts=2)
    assert client.get("/api/v1/test").status_code == 200
    assert session.calls == 2


def test_freshness_status():
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)
    assert freshness_status(now, datetime(2026, 12, 26, tzinfo=timezone.utc)) == "LIVE"
    assert freshness_status(now, datetime(2026, 12, 25, tzinfo=timezone.utc)) == "LIVE"
    assert freshness_status(now, datetime(2026, 12, 24, tzinfo=timezone.utc)) == "RECENT"
    assert freshness_status(now, datetime(2026, 12, 18, tzinfo=timezone.utc)) == "STALE"
    assert freshness_status(now, None) == "UNAVAILABLE"
