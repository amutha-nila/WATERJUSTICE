# Forecast Validation Report

## Source and scope

Source compilation:

- [CWC-derived DATA.md](https://raw.githubusercontent.com/diagram-chasing/cwc-flood-forecasts/main/DATA.md)
- Local compilation: `data/raw/daily.parquet`
- Station metadata: `data/raw/stations.csv`

The compilation states that daily rainfall `sum` is the correct daily rainfall
total, while `mean`, `max`, and `sum` are not interchangeable for levels,
flows and temperatures. It also documents:

- `-9990` as a missing water-level sentinel.
- large negative and five-figure rainfall totals as missing sentinels.
- misplaced-decimal water-level defects.
- datum changes in which stations may switch between absolute elevation and
  gauge-relative levels.

The selected reservoir water-level experiments initially appeared suspicious
because the merged variable extraction combined multiple datatype codes
(including HHS, HHT, HZF and HZS) and produced cross-code medians. This can
mix parameters/datum scales and is not a valid forecasting series.

The validated rerun uses one datatype code per target: HHS for water level and
MPS for rainfall. Rainfall uses `sum`, as documented. HHS reservoir values are
bounded against station FRL/MWL metadata and Kodumudi is bounded against
available highest-flow metadata.

## Reservoir scale investigation

Mettur HHS values were around a 234.51 m median and station metadata gives
240.790 m FRL and 242.62 m MWL, with isolated implausible maxima (including
3190.652 m). Bhavani Sagar HHS values were around a 274.469 m median and
metadata gives 278.892 m FRL and 280.42 m MWL. Kodumudi HHS values were around
122.601 m and metadata gives 128.14 m highest flow level.

The HHS-specific reservoir bounds removed implausible extremes; however, datum
consistency over time cannot be independently verified from the local source
metadata alone.

## Daily rainfall frequency

The source documentation identifies `sum` as the correct daily rainfall total.
The validated run therefore uses MPS `sum`, not MPS `mean`.

## Station authority

India-WRIS was searched, but no stable downloadable authoritative station
register with state metadata was verified. The local compilation metadata does
not contain state. Therefore all three candidates remain **unverified**:

- 0024-SRDCWC
- 0025-SRDCWC
- 011-SRDCBE

See `station_authority_match.csv`.

## Quality gates

Minimum valid observations: 3000. Every selected station-variable passed:

| Experiment | Valid observations |
|---|---:|
| Mettur water level | 3322 |
| Mettur rainfall | 3398 |
| Bhavani Sagar water level | 3550 |
| Bhavani Sagar rainfall | 3386 |
| Kodumudi water level | 4013 |
| Kodumudi rainfall | 18292 |

## Validated model comparison

All six quality-gated experiments were rerun. Positive improvement percentages
mean degradation relative to the best baseline; negative values mean the Random
Forest MAE is lower than the best baseline.

| Experiment | Test observations | Test range | RF MAE | RF RMSE | Persistence MAE | Persistence RMSE | Seasonal MAE | Seasonal RMSE | Best baseline | Improvement vs best MAE |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|---:|
| Mettur water level | 577 | 2024-09-27 to 2026-10-26 | 0.260862 | 0.848391 | 0.103487 | 0.161287 | 0.662251 | 0.952520 | persistence | +152.07% |
| Mettur rainfall | 533 | 2024-10-16 to 2026-10-26 | 4.895014 | 11.632113 | 4.258537 | 13.110935 | 5.134897 | 15.967992 | persistence | +14.95% |
| Bhavani Sagar water level | 633 | 2024-08-04 to 2026-10-27 | 2.750952 | 15.631913 | 1.653491 | 19.748739 | 2.057464 | 19.771163 | persistence | +66.37% |
| Bhavani Sagar rainfall | 531 | 2024-10-20 to 2026-10-26 | 3.406458 | 7.692495 | 2.796234 | 8.804373 | 3.291902 | 9.714229 | persistence | +21.82% |
| Kodumudi water level | 757 | 2024-08-02 to 2026-10-27 | 0.129320 | 0.236264 | 0.104535 | 0.200677 | 0.354387 | 0.634262 | persistence | +23.71% |
| Kodumudi rainfall | 3564 | 2015-08-02 to 2026-10-27 | 4.224133 | 11.085416 | 4.361841 | 15.397332 | 4.666891 | 15.871604 | persistence | -3.16% |

Only Kodumudi rainfall Random Forest MAE improved versus the best baseline
(3.16%). It must not be described as statewide or generally superior.

## Chronology and leakage

The supervised frame uses target `y` and only past shifted lags 1/2/3/7/14/30,
past-only 7-day rolling mean/std and calendar features. Split is chronological
60/20/20 by supervised row order. No target or future row enters lag/rolling
features.

## Prior experiments

Earlier mixed-variable/mean-based exploratory experiments remain in
`data/processed/real_forecasts/evaluation_results.json` and CSV. They are not
quality-validated and must not be used for conclusions.

## Remaining blockers

- Authoritative CWC/India-WRIS station register containing state metadata.
- Independent datum-change verification over each reservoir series.
- Official station code/name/coordinate reconciliation.
- No statewide or nationwide forecast claim is supported.
