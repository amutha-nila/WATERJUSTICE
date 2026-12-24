# WATERJUSTICE — Tamil Nadu Water Intelligence & Equitable Allocation

**Version 0.3 — strengthened research prototype**

This is a data-first decision-support prototype. It is not an operational government water-allocation platform and does not issue water-release orders.

## What changed in v0.3

- Fixed the daily time-series defect: missing calendar days are preserved as missing; lag-1 means the previous calendar day, not the previous available observation.
- Added calendar-aware lag features (1, 2, 3, 7, 14, 30 days), shifted rolling statistics, chronological 80/20 holdout and two baselines (persistence and 7-day seasonal naive).
- Added data-quality diagnostics for missing dates, coverage, longest gap, duplicates, zeros and IQR outliers (outliers are flagged, not automatically removed).
- Added named Erode district CWSS coverage groups from the Erode District Disaster Management Plan 2025–2026, plus a page-referenced evidence-notes file for retrieval. The dashboard no longer uses Community A/B/C placeholders.
- Added exact-ID-only population import template; no fuzzy matching or fabricated population is used.
- Improved allocation validation and fairness reporting (minimum satisfaction, Jain index and Gini inequality).
- Upgraded local document retrieval to hybrid TF-IDF + BM25 with page-level source metadata.
- Added optional LangGraph workflow and MCP server (`requirements-agents.txt`).
- Expanded tests for calendar gaps, model evaluation, missing trailing dates, named registry evidence and retrieval metadata.

## Named Tamil Nadu communities / coverage groups

`data/inputs/tamil_nadu_scheme_coverage.csv` is a small, source-backed registry transcribed from the Erode District Disaster Management Plan 2025–2026, printed pages 176–179 (PDF pages 184–187). A project-prepared summary with page references is included in `data/documents/erode_cwss_evidence_notes.txt`; it is not a substitute for the official PDF. It includes coverage descriptions such as:

- Arachalur TP + Vadugapatti TP + Avalpoondurai TP and 40 rural habitations (aggregate coverage description).
- Modakurichi TP + 21 rural habitations in Ganapathipalayam VP.
- Modakurichi TP + 16 rural habitations in Ganapathipalayam VP.
- 46 Pudur VP (46 rural habitations served).
- MS Mangalam VP (8 rural habitations served).

**Important:** these are named scheme coverage groups, not a complete 442-habitation roster. The report's design-supply figures are contextual scheme values, not current allocatable supply. Population values are not in this registry. The application requires independently sourced population and allocatable supply before it will run an allocation scenario. The named groups are actual names in the government report, but some labels describe combined scheme coverage rather than one individual habitation.

Official source: https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf

## Forecasting method and limitations

Target: station-specific daily discharge observations from the CWC-derived public compilation. The dataset is not a live API and is not bundled because its daily Parquet file is large.

- Missing calendar days remain NaN; no interpolation and no dropping of dates before lagging.
- Duplicate station-day records are aggregated by median and counted in the quality report.
- Negative and non-finite values are excluded; extreme values are flagged for review rather than automatically clipped.
- Features: calendar-day lags 1, 2, 3, 7, 14, 30; past-only rolling mean/std; calendar features.
- Model: RandomForestRegressor.
- Evaluation: chronological 80/20 holdout; one-step rolling evaluation using observed lag history.
- Baselines: persistence (lag 1) and weekly seasonal naive (lag 7).
- Metrics: MAE and RMSE. No accuracy claim is pre-filled.
- Recursive future forecasts require the most recent 30 calendar days to be fully observed. If they are not, the forecast is withheld instead of silently imputing.

The model is station-specific. Verify station metadata, basin membership, units, datum changes, sentinel values and physical plausibility before interpreting results. A candidate model that fails to beat baselines must be reported as such.

## Requirement and allocation

Estimated requirement = population × applicable LPCD. 55 LPCD is a rural service-level norm where applicable; verify the relevant standard. This is not measured demand.

Allocation uses max-min satisfaction. It is a mathematical scenario only and does not yet enforce hydraulic network flow, legal entitlements, environmental flows, treatment capacity, pressure, storage or conveyance constraints. Never use a CWSS design MLD figure as current allocatable supply.

To import population values, use `data/inputs/community_population_template.csv`. Each row must include an exact `coverage_id`, positive population, reference year, HTTPS source URL and verification status. Only exact ID joins are permitted. The template is intentionally empty.

## Run on Windows

1. Install Python 3.11 (64-bit).
2. Extract the ZIP.
3. Double-click `RUN_WATERJUSTICE.bat`.
4. The script installs core dependencies, downloads the CWC-derived station and daily data files, then starts Streamlit.

Manual commands:

```bash
py -3.11 -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/download_data.py
streamlit run app/dashboard.py
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py
streamlit run app/dashboard.py
```

## Optional MCP and LangGraph

Install only after the core app works:

```bash
pip install -r requirements-agents.txt
python -m waterjustice.mcp_server
```

The LangGraph workflow is in `waterjustice/agent_workflow.py`; instantiate it with `build_workflow()`. It accepts explicit population and verified allocatable supply inputs. These optional integrations are not required to launch the dashboard.

## Tests

```bash
pytest -q
```

Tests use small deterministic toy series only to verify code behaviour. They are not project observations, training data, or reported model results.

## Data sources

1. Central Water Commission observations as republished in `diagram-chasing/cwc-flood-forecasts`:
   - https://github.com/diagram-chasing/cwc-flood-forecasts
   - https://github.com/diagram-chasing/cwc-flood-forecasts/blob/main/DATA.md
2. Erode District Disaster Management Plan 2025–2026:
   - https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
3. Census population should be sourced from official Census of India records and joined only when administrative levels and coverage IDs match exactly. No population dataset is included in this version.

## Project tree

```text
WATERJUSTICE/
  app/dashboard.py
  waterjustice/ (data, forecasting, allocation, retrieval, API, network, MCP, LangGraph)
  scripts/download_data.py
  data/inputs/tamil_nadu_scheme_coverage.csv
  data/inputs/community_population_template.csv
  data/inputs/verified_connections_template.csv
  data/documents/ (place official policy PDFs here)
  tests/
  requirements.txt
  requirements-agents.txt
```
