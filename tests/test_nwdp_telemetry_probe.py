import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.nwdp_erode_telemetry_probe import NWDPTelemetryError, probe_all, validate_records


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


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_validate_telemetry_record():
    records = validate_records([RECORD], "Erode")
    assert records[0]["_parsed_observation_time"] == "2026-12-21T21:00:00"


def test_validate_rejects_negative_rainfall():
    record = dict(RECORD)
    record["Telemetry Hourly Rainfall (mm)"] = "-1"
    try:
        validate_records([record], "Erode")
        assert False, "Expected NWDPTelemetryError"
    except NWDPTelemetryError:
        pass


def test_probe_all_paginates_and_finds_latest():
    def get(url, timeout):
        offset = int(url.split("offset=")[-1].split("&")[0]) if "offset=" in url else 0
        if offset == 0:
            return FakeResponse({"success": True, "result": {"total": 2, "records": [RECORD]}})
        return FakeResponse({"success": True, "result": {"total": 2, "records": [{**RECORD, "Data Acquisition Time": "22-12-2026 01:00"}]}})

    result = probe_all("https://nwdp.nwic.gov.in", "resource-id", "Erode", 1, get=get)
    assert result["matching_records"] == 2
    assert result["validated_records"] == 2
    assert result["latest_observation"] == "2026-12-22T01:00:00"
