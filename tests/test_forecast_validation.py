from pathlib import Path
import pandas as pd

from scripts.validate_and_run_forecasts import make_features


ROOT = Path(__file__).resolve().parents[1]


def test_past_only_features_do_not_use_future():
    idx = pd.date_range("2020-01-01", periods=60, freq="D")
    series = pd.Series(range(60), index=idx, dtype=float)
    frame = make_features(series)
    date = frame.index[-1]
    assert frame.loc[date, "lag_1"] == series.loc[date - pd.Timedelta(days=1)]
    assert frame.loc[date, "lag_7"] == series.loc[date - pd.Timedelta(days=7)]
    assert frame.loc[date, "rolling_mean_7"] == series.loc[:date - pd.Timedelta(days=1)].tail(7).mean()


def test_quality_outputs_exist_and_cover_targets():
    quality = pd.read_csv(ROOT / "forecast_data_quality.csv")
    comparison = pd.read_csv(ROOT / "forecast_model_comparison.csv")
    assert len(quality) == 6
    assert set(comparison["status"]) == {"evaluated"}
    assert comparison["test_observations"].gt(0).all()


def test_authority_matches_are_unverified():
    matches = pd.read_csv(ROOT / "station_authority_match.csv")
    assert set(matches["match_status"]) == {"unverified"}
    assert set(matches["tamil_nadu_status"]) == {"unverified"}
