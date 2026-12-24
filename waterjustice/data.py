from __future__ import annotations

from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def data_status() -> dict:
    stations = RAW / "stations.csv"
    daily = RAW / "daily.parquet"
    return {
        "stations_exists": stations.exists() and stations.stat().st_size > 0,
        "daily_exists": daily.exists() and daily.stat().st_size > 0,
    }


def load_stations(path: Path | None = None) -> pd.DataFrame:
    source = path or RAW / "stations.csv"
    if not source.exists():
        raise FileNotFoundError("Station metadata has not been downloaded.")
    df = pd.read_csv(source)
    if "station_code" not in df.columns:
        raise ValueError("Station metadata schema is missing station_code.")
    return df


def station_daily(station_code: str, variable: str = "discharge", path: Path | None = None) -> tuple[pd.DataFrame, dict]:
    source = path or RAW / "daily.parquet"
    if not source.exists():
        raise FileNotFoundError("Daily observations have not been downloaded.")
    df = pq.read_table(source).to_pandas()
    if not {"station_code", "date_ist", "variable", "mean"}.issubset(df.columns):
        raise ValueError("Daily observations failed required-schema validation.")
    out = df[(df["station_code"].astype(str) == str(station_code)) & (df["variable"].astype(str).str.lower() == variable.lower())].copy()
    out["date"] = pd.to_datetime(out["date_ist"], errors="coerce")
    units = sorted({str(x) for x in out["unit"].dropna().unique()}) if "unit" in out else []
    return out, {"units": units, "duplicate_days": int(out["date"].duplicated().sum())}


def daily_calendar_series(observations: pd.DataFrame) -> pd.Series:
    if observations.empty:
        return pd.Series(dtype=float)
    df = observations.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["mean"] = pd.to_numeric(df["mean"], errors="coerce")
    df = df.dropna(subset=["date"])
    if df.empty:
        return pd.Series(dtype=float)
    daily = df.groupby("date")["mean"].median()
    idx = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    return daily.reindex(idx).astype(float)


def quality_report(series: pd.Series) -> dict:
    s = series.astype(float)
    idx = s.index
    missing = int(s.isna().sum())
    observed = int(s.notna().sum())
    total = int(len(s))
    if len(s):
        q1, q3 = s.quantile([0.25, 0.75])
        iqr = q3 - q1
        outliers = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())
    else:
        outliers = 0
    longest = 0
    run = 0
    for missing_value in s.isna():
        run = run + 1 if missing_value else 0
        longest = max(longest, run)
    return {
        "observed_days": observed,
        "missing_days": missing,
        "total_days": total,
        "coverage_pct": round(100 * observed / total, 2) if total else 0.0,
        "longest_missing_gap": longest,
        "iqr_outlier_days": outliers,
        "invalid_negative_days": int((s < 0).sum()),
        "start_date": str(idx.min().date()) if len(idx) else None,
        "end_date": str(idx.max().date()) if len(idx) else None,
    }


def load_community_registry(path: Path | None = None) -> pd.DataFrame:
    source = path or ROOT / "data" / "inputs" / "tamil_nadu_scheme_coverage.csv"
    df = pd.read_csv(source)
    required = {"coverage_id", "community_label", "scheme_name", "source_url", "evidence_location", "verification_status"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Community registry missing columns: {sorted(missing)}")
    return df
