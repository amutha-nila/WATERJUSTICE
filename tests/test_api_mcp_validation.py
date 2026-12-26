import pytest
from fastapi.testclient import TestClient

from waterjustice.api import app
from waterjustice.mcp_server import dispatch


client = TestClient(app)


def test_api_requirement_and_allocation_services():
    requirement = client.post("/api/v1/requirements", json={"population": 1000, "lpcd": 55})
    assert requirement.status_code == 200
    assert requirement.json()["estimated_requirement_lpd"] == 55000

    allocation = client.post(
        "/api/v1/allocations",
        json={"names": ["A", "B"], "requirements": [100, 100], "supply_lpd": 100},
    )
    assert allocation.status_code == 200
    assert allocation.json()["scenario_only"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"names": [], "requirements": [], "supply_lpd": 100},
        {"names": ["A"], "requirements": [], "supply_lpd": 100},
        {"names": ["A", "B"], "requirements": [100], "supply_lpd": 100},
        {"names": ["A"], "requirements": [-1], "supply_lpd": 100},
        {"names": ["A"], "requirements": [100], "supply_lpd": -1},
    ],
)
def test_api_allocation_rejects_invalid_inputs(payload):
    response = client.post("/api/v1/allocations", json=payload)
    assert response.status_code == 422


def test_mcp_dispatch_matches_api_allocation_core():
    result = dispatch(
        "optimise_allocation_scenario",
        {"names": ["A", "B"], "requirements": [100, 100], "supply_lpd": 100},
    )
    assert result["scenario_only"] is True
    assert result["total_allocated_lpd"] == 100


@pytest.mark.parametrize(
    "arguments",
    [
        {"names": [], "requirements": [], "supply_lpd": 100},
        {"names": ["A"], "requirements": [], "supply_lpd": 100},
        {"names": ["A"], "requirements": [-1], "supply_lpd": 100},
        {"names": ["A"], "requirements": [100], "supply_lpd": -1},
    ],
)
def test_mcp_dispatch_rejects_invalid_allocation_inputs(arguments):
    with pytest.raises(ValueError):
        dispatch("optimise_allocation_scenario", arguments)


def test_nwdp_freshness_and_observation_api():
    freshness_response = client.get("/api/v1/nwdp/telemetry/freshness")
    assert freshness_response.status_code == 200
    payload = freshness_response.json()
    assert payload["status"] in {"LIVE", "RECENT", "STALE", "UNAVAILABLE"}
    observations_response = client.get("/api/v1/nwdp/telemetry/observations?limit=5")
    assert observations_response.status_code == 200
    assert isinstance(observations_response.json(), list)
