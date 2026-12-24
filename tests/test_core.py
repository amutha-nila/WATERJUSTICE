import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import pytest
from waterjustice.requirements import estimate_domestic_requirement
from waterjustice.allocation import max_min_allocation
from waterjustice.forecasting import make_supervised, train_evaluate, recursive_forecast
from waterjustice.data import load_community_registry, quality_report
from waterjustice.retrieval import search_documents


def test_requirement():
    assert estimate_domestic_requirement(1000, 55) == 55000


def test_allocation_feasible():
    result = max_min_allocation(["Ganapathipalayam VP", "46 Pudur VP"], [100, 100], 100)
    assert abs(result["minimum_satisfaction"] - 0.5) < 1e-6
    assert abs(result["total_allocated_lpd"] - 100) < 1e-6
    assert result["scenario_only"] is True


def test_allocation_rejects_duplicate_names():
    with pytest.raises(ValueError): max_min_allocation(["same", "same"], [10, 10], 10)


def test_calendar_lag_does_not_compress_missing_day():
    idx = pd.date_range("2024-01-01", periods=40, freq="D").delete(10)
    s = pd.Series(np.arange(len(idx), dtype=float), index=idx).asfreq("D")
    frame = make_supervised(s)
    # Jan 12 has Jan 11 missing, therefore lag_1 must be missing and the row dropped.
    assert pd.Timestamp("2024-01-12") not in frame.index


def test_forecasting_chronological_baselines():
    idx = pd.date_range("2020-01-01", periods=260, freq="D")
    values = 100 + 15 * np.sin(np.arange(len(idx)) * 2 * np.pi / 7) + np.arange(len(idx)) * 0.02
    model, metrics, evaluation = train_evaluate(pd.Series(values, index=idx))
    assert metrics["n_test"] > 20
    assert metrics["train_end"] < metrics["test_start"] < metrics["test_end"]
    assert {"random_forest", "persistence_lag_1", "seasonal_naive_lag_7"}.issubset(evaluation.columns)


def test_forecast_refuses_missing_trailing_days():
    idx = pd.date_range("2020-01-01", periods=80, freq="D")
    s = pd.Series(np.arange(80, dtype=float), index=idx)
    class Dummy:
        def predict(self, X): return np.array([1.0])
    s.iloc[-1] = np.nan
    with pytest.raises(ValueError): recursive_forecast(s, Dummy(), 3)


def test_community_registry_has_named_evidence_rows():
    df = load_community_registry()
    assert len(df) >= 4
    assert df["community_label"].str.contains("Pudur|Ganapathipalayam|Mangalam|Arachalur", case=False).any()
    assert df["source_url"].str.startswith("https://").all()
    assert not df["allocation_ready"].any()


def test_quality_report_keeps_missing_days_visible():
    idx = pd.date_range("2024-01-01", periods=5, freq="D")
    s = pd.Series([1, 2, np.nan, 4, 5], index=idx)
    q = quality_report(s)
    assert q["missing_days"] == 1
    assert q["coverage_pct"] == 80


def test_hybrid_retrieval_page_metadata(tmp_path):
    (tmp_path / "policy.txt").write_text("Rural water supply planning standards and village water service levels. " * 5)
    result = search_documents(tmp_path, "rural water supply planning", top_k=1)
    assert result and result[0]["page"] == 1
    assert result[0]["retrieval_method"] == "hybrid_tfidf_bm25"
