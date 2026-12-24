from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor


def make_supervised(series: pd.Series) -> pd.DataFrame:
    s = pd.Series(series, dtype=float).copy()
    s.index = pd.to_datetime(s.index)
    s = s.asfreq("D")
    frame = pd.DataFrame({"y": s})
    for lag in (1, 2, 3, 7, 14, 30):
        frame[f"lag_{lag}"] = s.shift(lag)
    frame["rolling_mean_7"] = s.shift(1).rolling(7).mean()
    frame["rolling_std_7"] = s.shift(1).rolling(7).std()
    frame["dayofweek"] = frame.index.dayofweek
    frame["month"] = frame.index.month
    frame["dayofyear"] = frame.index.dayofyear
    lag_columns = [c for c in frame if c.startswith("lag_")]
    frame = frame.dropna()
    return frame


def _features(frame: pd.DataFrame):
    columns = [c for c in frame.columns if c != "y"]
    return frame[columns].astype(float), columns


def train_evaluate(series: pd.Series):
    frame = make_supervised(series)
    if len(frame) < 40:
        raise ValueError("Insufficient complete history for chronological evaluation.")
    split = max(1, int(len(frame) * 0.8))
    if len(frame) - split < 5:
        raise ValueError("Insufficient holdout history for chronological evaluation.")
    train, test = frame.iloc[:split], frame.iloc[split:]
    X_train, columns = _features(train)
    X_test = test[columns].astype(float)
    y_train, y_test = train["y"].astype(float), test["y"].astype(float)
    model = RandomForestRegressor(n_estimators=200, random_state=42, min_samples_leaf=2, n_jobs=1)
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    persistence = test["lag_1"].astype(float)
    seasonal = test["lag_7"].astype(float)
    def mae(a, b):
        return float(np.mean(np.abs(np.asarray(a) - np.asarray(b))))
    def rmse(a, b):
        return float(np.sqrt(np.mean((np.asarray(a) - np.asarray(b)) ** 2)))
    metrics = {
        "n_test": int(len(test)),
        "train_end": str(train.index.max().date()),
        "test_start": str(test.index.min().date()),
        "test_end": str(test.index.max().date()),
        "model_mae": mae(y_test, pred),
        "model_rmse": rmse(y_test, pred),
        "persistence_mae": mae(y_test, persistence),
        "persistence_rmse": rmse(y_test, persistence),
        "seasonal_7day_mae": mae(y_test, seasonal),
        "seasonal_7day_rmse": rmse(y_test, seasonal),
        "beats_persistence_mae": mae(y_test, pred) < mae(y_test, persistence),
        "beats_weekly_seasonal_mae": mae(y_test, pred) < mae(y_test, seasonal),
    }
    evaluation = pd.DataFrame({
        "date": test.index,
        "actual": y_test.values,
        "random_forest": pred,
        "persistence_lag_1": persistence.values,
        "seasonal_naive_lag_7": seasonal.values,
    }).set_index("date")
    return model, metrics, evaluation


def recursive_forecast(series: pd.Series, model, horizon: int):
    if horizon < 1 or horizon > 14:
        raise ValueError("Forecast horizon must be between 1 and 14 days.")
    s = pd.Series(series, dtype=float).copy().asfreq("D")
    if len(s) < 30 or s.iloc[-30:].isna().any():
        raise ValueError("The recent 30-calendar-day window is not completely observed.")
    history = s.copy()
    rows = []
    for step in range(horizon):
        date = history.index.max() + pd.Timedelta(days=1)
        features = {
            "lag_1": history.iloc[-1], "lag_2": history.iloc[-2], "lag_3": history.iloc[-3],
            "lag_7": history.iloc[-7], "lag_14": history.iloc[-14], "lag_30": history.iloc[-30],
            "rolling_mean_7": history.iloc[-7:].mean(), "rolling_std_7": history.iloc[-7:].std(),
            "dayofweek": date.dayofweek, "month": date.month, "dayofyear": date.dayofyear,
        }
        frame = pd.DataFrame([features])
        pred = float(model.predict(frame)[0])
        rows.append({"date": date, "forecast": pred})
        history.loc[date] = pred
    return pd.DataFrame(rows).set_index("date")
