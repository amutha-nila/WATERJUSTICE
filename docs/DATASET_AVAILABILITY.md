# Dataset Availability Report

This report records verified downloads and identified official portals. It does not claim data were obtained when only a portal was identified.

## CWC-derived observations

- Downloaded station metadata: `data/raw/stations.csv`
- Downloaded observations: `data/raw/daily.parquet`
- Compilation source: https://github.com/diagram-chasing/cwc-flood-forecasts/blob/main/DATA.md
- Station metadata URL: https://raw.githubusercontent.com/diagram-chasing/cwc-flood-forecasts/main/data/stations.csv
- Daily data URL: https://diagram-chasing.github.io/cwc-flood-forecasts/daily.parquet
- Station records: 1742
- Station columns: `station_code`, `name`, `lat`, `lon`, `type`, `nearest_town`, `warning_level`, `danger_level`, `frl`, `mwl`, `highest_flow_level`
- Observation records: 34,923,111
- Observation columns: `station_code`, `datatype_code`, `variable`, `unit`, `source_type`, `date_ist`, `min`, `mean`, `max`, `sum`, `n_obs`
- Observed date range: 1900-06-15 to 2026-10-27
- Units observed: m, mm, degC, cumec, pct, mcm, sqkm; 14,659,795 unit values are null in Parquet metadata
- Variable values include water_level, rainfall, reservoir variables, discharge and other/encoded variables.
- 152 station metadata rows fall within a broad latitude/longitude Tamil Nadu bounding box. This is not exact Tamil Nadu membership because state is absent and the box includes neighbouring regions.
- The dataset is a third-party compilation, not a live CWC API or verified official download. State membership, station metadata, unit mappings and sentinel values require source review.

## Erode scheme coverage extract

- Official document: https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
- Structured extract: `data/inputs/tamil_nadu_scheme_coverage.csv`
- 5 aggregate coverage records.
- Supports scheme/coverage identification and evidence review, not habitation rosters or current verified supply.

## Population

- Portal: https://censusindia.gov.in/census.website/data/census-tables
- Status: identified, not integrated.
- No exact downloadable population file or defensible administrative join was verified, so requirement calculation remains disabled for registry records.

## Reservoir / groundwater / water supply

- India-WRIS portal: https://indiawris.gov.in/wris/#/ (identified; no stable verified direct download URL)
- CGWB Ground Water Data: https://cgwb.gov.in/ground-water-data (identified; no stable verified direct download URL)
- IMD MAUSAM: https://mausam.imd.gov.in/ (identified; no stable verified direct Tamil Nadu dataset download URL)
- TWAD Board: https://twadboard.tn.gov.in/ (identified; no verified scheme supply/download URL)

No verified supply dataset was downloaded, so Module 3 shortage and operational supply remain unavailable. `data/inputs/verified_supply_template.csv` is accepted only for future source-verified records.

## Forecasting support

- Suitable targets present: station-specific discharge, water level, rainfall and reservoir variables where station/variable records exist.
- Forecasting must be station/variable-specific and cannot be claimed for Tamil Nadu until exact station membership is established.
- Real targets have not been used to publish model accuracy; no model metrics can be claimed without a reproducible station-specific run.
