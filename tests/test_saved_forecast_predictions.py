from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error


ROOT = Path(__file__).resolve().parents[1]
PREDICTIONS = ROOT / "data" / "processed" / "real_forecasts" / "test_predictions"
COMPARISON = pd.read_csv(ROOT / "forecast_model_comparison.csv")


def test_saved_predictions_recalculate_random_forest_metrics():
    if not PREDICTIONS.exists():
        raise AssertionError("Forecast predictions were not generated")
    for _, reported in COMPARISON.iterrows():
        path = PREDICTIONS / f"{reported['station_code']}_{reported['variable']}_test_predictions.csv"
        data = pd.read_csv(path)
        mae = mean_absolute_error(data["actual"], data["random_forest"])
        rmse = np.sqrt(mean_squared_error(data["actual"], data["random_forest"]))
        assert len(data) == reported["test_observations"]
        assert np.isclose(mae, reported["random_forest_mae"], rtol=1e-10, atol=1e-10)
        assert np.isclose(rmse, reported["random_forest_rmse"], rtol=1e-10, atol=1e-10)
