# Forecast Reproducibility

## Command

From the project root:

```powershell
python scripts/run_reproducible_forecasts.py
python -m pytest -q
```

The command reruns the existing quality-gated experiments; it does not change
the validated target selection or bounds.

## Inputs

- `data/raw/daily.parquet`
- `data/raw/stations.csv`

## Outputs

- `forecast_data_quality.csv`
- `forecast_model_comparison.csv`
- `data/processed/real_forecasts/experiment_metadata.json`
- `data/processed/real_forecasts/test_predictions/*_test_predictions.csv`
- `data/processed/real_forecasts/validated_evaluation_results.json`

Each test-prediction CSV contains date, actual, Random Forest prediction,
lag-1 persistence prediction and lag-7 seasonal-naive prediction.

## Randomness and model

Random seed: 42.

RandomForestRegressor parameters:

- `n_estimators=150`
- `random_state=42`
- `min_samples_leaf=2`
- `n_jobs=-1`

## Independent recalculation

Tests load each saved prediction file and independently calculate MAE and RMSE
with scikit-learn, then compare to `forecast_model_comparison.csv`.

## Station authority limitation

These candidates remain unverified; station state metadata is not present in
the local authority source. No bounding-box classification is used.
