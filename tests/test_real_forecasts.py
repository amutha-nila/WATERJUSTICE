from pathlib import Path
import pandas as pd
import pytest

from scripts.train_real_forecasts import load_station_variable, make_features
from waterjustice.api import app


ROOT = Path(__file__).resolve().parents[1]
PARQUET = ROOT / "data" / "raw" / "daily.parquet"


@pytest.mark.skipif(not PARQUET.exists(), reason="Real CWC-derived Parquet not downloaded")
def test_real_station_variable_load_and_calendar():
    data, unit = load_station_variable("011-SRDCBE", "rainfall")
    assert not data.empty
    assert unit == "mm"
    assert data.index.is_monotonic_increasing
    assert data["value"].dropna().ge(0).all()


def test_feature_engineering_uses_past_only_values():
    idx = pd.date_range("2020-01-01", periods=40, freq="D")
    series = pd.Series(range(40), index=idx, dtype=float)
    frame = make_features(series)
    first_complete = frame.index.min()
    assert frame.loc[first_complete, "lag_1"] == series.loc[first_complete - pd.Timedelta(days=1)]
    assert "y" in frame


def test_api_app_registered():
    paths = {route.path for route in app.routes}
    assert "/health" in paths
    assert "/api/v1/communities" in paths
