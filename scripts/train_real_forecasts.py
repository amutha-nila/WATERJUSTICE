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
OUTPUT = ROOT / "data" / "processed" / "real_forecasts"

# Provisional station-name/nearest-town matches from the source portal metadata.
# State membership is not encoded in the station file; these are not claimed
# to be authoritative Tamil Nadu station membership.
TARGETS = [
    ("0024-SRDCWC", "Mettur Reservoir", "water_level"),
    ("0024-SRDCWC", "Mettur Reservoir", "rainfall"),
    ("0025-SRDCWC", "Bhavani Sagar Dam", "water_level"),
    ("0025-SRDCWC", "Bhavani Sagar Dam", "rainfall"),
    ("011-SRDCBE", "KODUMUDI", "water_level"),
    ("011-SRDCBE", "KODUMUDI", "rainfall"),
]


def load_station_variable(station_code: str, variable: str) -> tuple[pd.DataFrame, str]:
    dataset = ds.dataset(PARQUET, format="parquet")
    table = dataset.to_table(
        columns=["station_code", "variable", "unit", "date_ist", "mean", "datatype_code", "n_obs"],
        filter=(ds.field("station_code") == station_code) & (ds.field("variable") == variable),
    )
    df = table.to_pandas()
    if df.empty:
        return df, ""
    df["date"] = pd.to_datetime(df["date_ist"], errors="coerce")
    df["value"] = pd.to_numeric(df["mean"], errors="coerce")
    units = sorted(df["unit"].dropna().astype(str).unique().tolist())
    if len(units) != 1:
        unit = "|".join(units)
    else:
        unit = units[0]
    df = df.dropna(subset=["date"])
    # Portal compilation documents -9990 and five-figure rainfall sentinels.
    df = df[~((df["value"] <= -999) | ((variable == "rainfall") & (df["value"] >= 10000)))]
    if variable == "rainfall":
        df = df[df["value"] >= 0]
    df = df.groupby("date", as_index=True)["value"].median().sort_index().to_frame("value")
    df = df.asfreq("D")
    return df, unit


def make_features(series: pd.Series) -> pd.DataFrame:
    s = pd.Series(series, dtype=float).asfreq("D")
    frame = pd.DataFrame({"y": s})
    for lag in (1, 2, 3, 7, 14, 30):
        frame[f"lag_{lag}"] = s.shift(lag)
    frame["rolling_mean_7"] = s.shift(1).rolling(7).mean()
    frame["rolling_std_7"] = s.shift(1).rolling(7).std()
    frame["dayofweek"] = frame.index.dayofweek
    frame["month"] = frame.index.month
    frame["dayofyear"] = frame.index.dayofyear
    return frame.dropna()


def metrics(y, pred, variable: str) -> dict:
    y = np.asarray(y, dtype=float)
    pred = np.asarray(pred, dtype=float)
    nonzero = y != 0
    mape = (float(np.mean(np.abs((y[nonzero] - pred[nonzero]) / y[nonzero])) * 100)
            if variable != "rainfall" and nonzero.any() else None)
    return {
        "mae": float(mean_absolute_error(y, pred)),
        "rmse": float(np.sqrt(mean_squared_error(y, pred))),
        "mape": mape,
        "n": int(len(y)),
    }


def evaluate(station_code: str, station_name: str, variable: str):
    data, unit = load_station_variable(station_code, variable)
    if data.empty:
        return {"station_code": station_code, "station_name": station_name, "variable": variable, "status": "no_data"}
    frame = make_features(data["value"])
    if len(frame) < 100:
        return {"station_code": station_code, "station_name": station_name, "variable": variable, "unit": unit,
                "status": "insufficient_history", "rows": int(len(frame))}
    n = len(frame)
    train_end = int(n * 0.60)
    validation_end = int(n * 0.80)
    train = frame.iloc[:train_end]
    validation = frame.iloc[train_end:validation_end]
    test = frame.iloc[validation_end:]
    if len(validation) < 20 or len(test) < 20:
        return {"station_code": station_code, "station_name": station_name, "variable": variable, "unit": unit,
                "status": "insufficient_split", "rows": int(n)}
    feature_columns = [c for c in frame.columns if c != "y"]
    model = RandomForestRegressor(n_estimators=150, random_state=42, min_samples_leaf=2, n_jobs=-1)
    model.fit(train[feature_columns], train["y"])
    test_pred = model.predict(test[feature_columns])
    persistence = test["lag_1"].to_numpy()
    seasonal = test["lag_7"].to_numpy()
    model_metrics = metrics(test["y"], test_pred, variable)
    persistence_metrics = metrics(test["y"], persistence, variable)
    seasonal_metrics = metrics(test["y"], seasonal, variable)
    result = {
        "station_code": station_code,
        "station_name": station_name,
        "variable": variable,
        "unit": unit,
        "status": "evaluated",
        "match_status": "provisional_name_nearest_town_match_not_state_authoritative",
        "calendar_start": str(data.index.min().date()),
        "calendar_end": str(data.index.max().date()),
        "source_rows": int(len(data)),
        "supervised_rows": int(n),
        "train_period": [str(train.index.min().date()), str(train.index.max().date())],
        "validation_period": [str(validation.index.min().date()), str(validation.index.max().date())],
        "test_period": [str(test.index.min().date()), str(test.index.max().date())],
        "features": feature_columns,
        "model": "RandomForestRegressor(n_estimators=150,min_samples_leaf=2,random_state=42)",
        "random_forest": model_metrics,
        "persistence_lag1": persistence_metrics,
        "seasonal_naive_lag7": seasonal_metrics,
    }
    return result


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    stations = pd.read_csv(STATIONS)
    results = []
    for code, name, variable in TARGETS:
        row = stations[stations["station_code"].astype(str) == code]
        if row.empty:
            results.append({"station_code": code, "station_name": name, "variable": variable, "status": "station_missing"})
            continue
        result = evaluate(code, name, variable)
        results.append(result)
        print(json.dumps(result, indent=2))
    (OUTPUT / "evaluation_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    pd.DataFrame(results).to_csv(OUTPUT / "evaluation_results.csv", index=False)
    print(f"Saved results to {OUTPUT}")


if __name__ == "__main__":
    main()
