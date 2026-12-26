import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.nwdp_erode_rainfall_probe import NWDPProbeError, probe_latest, validate_records


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


ERODE_RECORD = {
    "Station Code": "TNSWML0185",
    "Station Name": "Ammapettai",
    "State": "Tamil Nadu",
    "District": "Erode",
    "latitude": "11.62083",
    "longitude": "77.74278",
    "Data Acquisition Time": "2026-06-30 08:30:00",
    "Rainfall (mm)": "2",
}


def test_validate_erode_record():
    records = validate_records([ERODE_RECORD], "Erode")
    assert records[0]["Rainfall (mm)"] == "2"
    assert records[0]["_parsed_observation_time"].startswith("2026-06-30")


def test_validate_rejects_missing_fields():
    record = dict(ERODE_RECORD)
    record.pop("Rainfall (mm)")
    try:
        validate_records([record], "Erode")
        assert False, "Expected NWDPProbeError"
    except NWDPProbeError:
        pass


def test_probe_latest_with_mocked_ckan():
    calls = []

    def get(url, timeout):
        calls.append(url)
        if "limit=0" in url:
            return FakeResponse({"success": True, "result": {"total": 1, "records": []}})
        return FakeResponse({"success": True, "result": {"total": 1, "records": [ERODE_RECORD]}})

    result = probe_latest("https://nwdp.nwic.gov.in", "resource-id", "Erode", 5, get=get)
    assert len(calls) == 2
    assert result["returned_records"] == 1
    assert result["latest_observation"].startswith("2026-06-30")
    assert result["classification"] == "PERIODIC/HISTORICAL_STALE"
