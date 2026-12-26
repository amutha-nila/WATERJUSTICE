import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.nwdp_ingestion_worker import interval_seconds


def test_worker_interval_is_bounded(monkeypatch):
    monkeypatch.setenv("NWDP_POLL_INTERVAL_SECONDS", "5")
    assert interval_seconds() == 60
    monkeypatch.setenv("NWDP_POLL_INTERVAL_SECONDS", "7200")
    assert interval_seconds() == 7200


def test_worker_invalid_interval_fallback(monkeypatch):
    monkeypatch.setenv("NWDP_POLL_INTERVAL_SECONDS", "invalid")
    assert interval_seconds() == 3600
