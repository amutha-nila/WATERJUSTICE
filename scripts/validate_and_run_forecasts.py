from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


ROOT = Path(__file__).resolve().parents[1]
PARQUET = ROOT / "data" / "raw" / "daily.parquet"
STATIONS = ROOT / "data" / "raw" / "stations.csv"
OUTPUT = ROOT
MIN_VALID = 3000
TARGETS = [
    ("0024-SRDCWC", "Mettur Reservoir", "water_level"),
    ("0024-SRDCWC", "Mettur Reservoir", "rainfall"),
    ("0025-SRDCWC", "Bhavani Sagar Dam", "water_level"),
    ("0025-SRDCWC", "Bhavani Sagar Dam", "rainfall"),
    ("011-SRDCBE", "KODUMUDI", "water_level"),
    ("011-SRDCBE", "KODUMUDI", "rainfall"),
]


def load_code(station_code: str, variable: str) -> tuple[pd.Series, dict]:
    datatype = "HHS" if variable == "water_level" else "MPS"
    dataset = ds.dataset(PARQUET, format="parquet")
    table = dataset.to_table(
        columns=["station_code", "datatype_code", "variable", "unit", "date_ist", "mean", "sum", "n_obs"],
        filter=(ds.field("station_code") == station_code)
        & (ds.field("datatype_code") == datatype)
        & (ds.field("variable") == variable),
    )
    df = table.to_pandas()
    if df.empty:
        return pd.Series(dtype=float), {"datatype_code": datatype, "source_rows": 0}
    df["date"] = pd.to_datetime(df["date_ist"], errors="coerce")
    field = "sum" if variable == "rainfall" else "mean"
    df["value"] = pd.to_numeric(df[field], errors="coerce")
    df = df.dropna(subset=["date", "value"])
    df = df.groupby("date", as_index=True)["value"].median().sort_index()
    quality = {
        "datatype_code": datatype,
        "source_rows": int(len(df)),
        "duplicate_rows": int(table.to_pandas()["date_ist"].duplicated().sum()),
        "unit": "|".join(sorted(df_unit for df_unit in table.to_pandas()["unit"].dropna().astype(str).unique())),
        "source_period": [str(df.index.min().date()), str(df.index.max().date())] if len(df) else None,
    }
    return df, quality


def make_features(series: pd.Series) -> pd.DataFrame:
    s = series.astype(float).asfreq("D")
    frame = pd.DataFrame({"y": s})
    for lag in (1, 2, 3, 7, 14, 30):
        frame[f"lag_{lag}"] = s.shift(lag)
    frame["rolling_mean_7"] = s.shift(1).rolling(7).mean()
    frame["rolling_std_7"] = s.shift(1).rolling(7).std()
    frame["dayofweek"] = frame.index.dayofweek
    frame["month"] = frame.index.month
    frame["dayofyear"] = frame.index.dayofyear
    return frame.dropna()


def metrics(y, pred) -> tuple[float, float]:
    return (
        float(mean_absolute_error(y, pred)),
        float(np.sqrt(mean_squared_error(y, pred))),
    )


def validate(series: pd.Series, station_code: str, variable: str, stations: pd.DataFrame) -> tuple[bool, str, pd.Series]:
    station = stations[stations["station_code"] == station_code].iloc[0]
    s = series.copy()
    s = s[(s >= 0) & (s < 10000)]
    if variable == "rainfall":
        s = s[s >= 0]
        plausible = True
    else:
        # Reservoir metadata FRL/MWL provide station-specific plausibility bounds.
        if station["type"] == "Inflow":
            frl = pd.to_numeric(pd.Series([station["frl"]]), errors="coerce").iloc[0]
            mwl = pd.to_numeric(pd.Series([station["mwl"]]), errors="coerce").iloc[0]
            upper = max(float(frl), float(mwl)) * 1.25 if pd.notna(frl) or pd.notna(mwl) else np.inf
            s = s[s <= upper]
            plausible = pd.notna(frl) or pd.notna(mwl)
        else:
            plausible = pd.notna(station["highest_flow_level"])
            upper = float(station["highest_flow_level"]) * 1.5 if plausible else np.inf
            s = s[s <= upper]
    if not plausible:
        return False, "station metadata lacks plausibility bounds", s
    if len(s) < MIN_VALID:
        return False, f"valid observations {len(s)} below minimum {MIN_VALID}", s
    if s.index.to_series().diff().dropna().dt.days.value_counts().max() < 0:
        return False, "unusable calendar", s
    return True, "quality checks passed", s


def run():
    stations = pd.read_csv(STATIONS)
    quality_rows = []
    comparison_rows = []
    experiments = []
    metadata = []
    predictions_dir = OUTPUT / "data" / "processed" / "real_forecasts" / "test_predictions"
    predictions_dir.mkdir(parents=True, exist_ok=True)
    for code, name, variable in TARGETS:
        series, source_quality = load_code(code, variable)
        passed, reason, filtered = validate(series, code, variable, stations)
        quality_rows.append({
            "station_code": code,
            "station_name": name,
            "variable": variable,
            "datatype_code": source_quality["datatype_code"],
            "unit": source_quality["unit"],
            "source_rows": source_quality["source_rows"],
            "valid_observations": int(len(filtered)),
            "minimum_required": MIN_VALID,
            "source_period": json.dumps(source_quality["source_period"]),
            "status": "passed" if passed else "failed",
            "reason": reason,
        })
        if not passed:
            experiments.append({
                "station_code": code, "station_name": name, "variable": variable,
                "status": "not_evaluated", "reason": reason,
            })
            continue
        frame = make_features(filtered)
        if len(frame) < 100:
            experiments.append({"station_code": code, "station_name": name, "variable": variable,
                                "status": "not_evaluated", "reason": "insufficient supervised rows"})
            continue
        n = len(frame)
        train_end = int(n * 0.60)
        validation_end = int(n * 0.80)
        train = frame.iloc[:train_end]
        validation = frame.iloc[train_end:validation_end]
        test = frame.iloc[validation_end:]
        if len(validation) < 20 or len(test) < 20:
            experiments.append({"station_code": code, "station_name": name, "variable": variable,
                                "status": "not_evaluated", "reason": "insufficient split"})
            continue
        features = [c for c in frame.columns if c != "y"]
        model = RandomForestRegressor(n_estimators=150, random_state=42, min_samples_leaf=2, n_jobs=-1)
        model.fit(train[features], train["y"])
        pred = model.predict(test[features])
        rf_mae, rf_rmse = metrics(test["y"], pred)
        pers_mae, pers_rmse = metrics(test["y"], test["lag_1"])
        seas_mae, seas_rmse = metrics(test["y"], test["lag_7"])
        best_mae = min(pers_mae, seas_mae)
        improvement = (rf_mae - best_mae) / best_mae * 100
        row = {
            "station_code": code, "station_name": name, "variable": variable,
            "status": "evaluated", "unit": source_quality["unit"],
            "valid_observations": int(len(filtered)), "test_observations": int(len(test)),
            "test_start": str(test.index.min().date()), "test_end": str(test.index.max().date()),
            "random_forest_mae": rf_mae, "random_forest_rmse": rf_rmse,
            "persistence_mae": pers_mae, "persistence_rmse": pers_rmse,
            "seasonal_naive_mae": seas_mae, "seasonal_naive_rmse": seas_rmse,
            "best_baseline": "persistence" if pers_mae <= seas_mae else "seasonal_naive",
            "improvement_pct_vs_best_mae": improvement,
        }
        comparison_rows.append(row)
        experiments.append(row)
        metadata.append({
            "station_code": code,
            "station_name": name,
            "datatype_code": source_quality["datatype_code"],
            "variable": variable,
            "unit": source_quality["unit"],
            "source_period": source_quality["source_period"],
            "valid_observation_count": int(len(filtered)),
            "train_period": [str(train.index.min().date()), str(train.index.max().date())],
            "validation_period": [str(validation.index.min().date()), str(validation.index.max().date())],
            "test_period": [str(test.index.min().date()), str(test.index.max().date())],
            "split_method": "chronological supervised-row 60/20/20",
            "minimum_valid_observations": MIN_VALID,
            "model": "RandomForestRegressor",
            "model_parameters": {"n_estimators": 150, "random_state": 42, "min_samples_leaf": 2, "n_jobs": -1},
            "random_seed": 42,
            "features": features,
        })
        pd.DataFrame({
            "date": test.index,
            "actual": test["y"].to_numpy(),
            "random_forest": pred,
            "persistence_lag1": test["lag_1"].to_numpy(),
            "seasonal_naive_lag7": test["lag_7"].to_numpy(),
        }).to_csv(predictions_dir / f"{code}_{variable}_test_predictions.csv", index=False)

    pd.DataFrame(quality_rows).to_csv(OUTPUT / "forecast_data_quality.csv", index=False)
    pd.DataFrame(comparison_rows).to_csv(OUTPUT / "forecast_model_comparison.csv", index=False)
    (OUTPUT / "data" / "processed" / "real_forecasts" / "experiment_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    (OUTPUT / "data" / "processed" / "real_forecasts" / "validated_evaluation_results.json").write_text(
        json.dumps(experiments, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    run()
