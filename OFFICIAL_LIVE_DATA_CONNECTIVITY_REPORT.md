# Official Live Data Connectivity Report

Audit date: 2026-12-26.

## 2026-12-26 NWDP freshness follow-up

### Production ingestion update

The public telemetry dataset is persisted in SQLite at
`data/nwdp/waterjustice.sqlite3` (Docker volume `nwdp_data`). Ingestion
normalizes source-local Asia/Kolkata timestamps to UTC, stores retrieval time
and provenance, and deduplicates by source/resource/station/observation.
The API exposes freshness and observations, and the dashboard includes a
NWDP telemetry rainfall page. A real public ingestion smoke test stored 1,039
records; newest stored observation was 2026-12-21 15:30 UTC (2026-12-21 21:00
Asia/Kolkata), lag 122.38 hours and status RECENT under the configured
24-hour LIVE / 168-hour RECENT thresholds. This is not LIVE.

The Tamil Nadu telemetry hourly rainfall package was additionally verified:

- https://nwdp.nwic.gov.in/en/dataset/rainfall-telemetry-hourly-tamil-nadu-sw-gw
- Public 2026-2030 resource:
  `21b02519-f3d3-409d-a091-94332d848a8e`
- Resource metadata was modified 2026-12-26 00:45 UTC.
- A full CKAN pagination scan of District=Erode records found 1,039 matching
  records and 1,039 validated records.
- Actual maximum observation timestamp: 2026-12-21 21:00 (not merely
  metadata modification time).
- Stations: Bhavanisagar Dam, Kalingarayan Anicut, LBP Quarters Campus.
- This is newer than the manual 2025-2026 dataset's 2026-06-30 maximum, but
  is stale relative to the 2026-12-26 audit (approximately five days old).
- Status: **HISTORICAL/STALE** for live use; periodic ingestion is technically
  feasible through the public CKAN API, but regular update cadence was not
  established and metadata freshness alone is not evidence of observation
  freshness.

## IMD

### 2026-12-26 API access follow-up

Official API documentation is public, while the account registration page
requires an approved government/institution email domain and CAPTCHA.
Unauthenticated probes of documented district-rainfall, current-weather,
cityforecast and cityforecast-mapping paths returned HTTP 401.
No public Erode station/district identity or real observation was established.
A credential-ready client/schema/API/dashboard status was added; no credentials
or observations are bundled and live access is not claimed.

- Public API portal: https://api.imd.gov.in/public/
- Public API reference: https://api.imd.gov.in/public/api_reference.html
- MAUSAM: https://mausam.imd.gov.in/
- DSP: https://dsp.imdpune.gov.in/

Official API reference documents city forecast, current weather/AWS-ARG,
district rainfall and other endpoints. Public unauthenticated probes for
`cityforecast_mapping`, `cityforecast` and `current_wx` returned HTTP 401.
The reference is not sufficient to prove a public-key-free Erode station or
district interface. Registration/API credentials or IP/application access
requirements must be confirmed from the official portal.

No real Erode IMD observations were retrieved. Status:
**READY/BLOCKED** unless official credentials/access are supplied.

## CWC

- RSMS public dashboard: https://rsms.cwc.gov.in/frameWork/web/public-dashboard
- CWC NWDP dataset:
  https://nwdp.nwic.gov.in/en/dataset/reservoir-water-level-manual-daily-centre-water-commission_cwc
- CWC: https://cwc.gov.in/
- Flood forecast: https://ffs.india-water.gov.in/

The NWDP CWC reservoir dataset has four listed resources, only Odisha and
Madhya Pradesh in the inspected resource names. Mettur and Bhavani Sagar were
not present in verified resources. The RSMS public-dashboard shell was
reachable, but usable Mettur/Bhavani Sagar observations and a supported
download/API contract were not established.

No real Mettur or Bhavani Sagar observations were retrieved.

## NWDP/NWIC

The CKAN catalogue and public datastore API are accessible. Verified rainfall
dataset:

- https://nwdp.nwic.gov.in/en/dataset/rainfall-manual-daily-tamilnadu
- Resource: `973b5220-5327-4a90-a276-2ce0904f5674`
- API: `/api/3/action/datastore_search`
- Access: public CKAN datastore; no credentials used.
- Resource: `2025-2026`, 315,584 total records.
- Erode filter records: 15,683.
- Example station: `TNSWML0185`, Ammapettai, lat 11.62083, lon 77.74278.
- Latest verified Erode records returned: through 2026-06-30 08:30.
- The latest record in the response window for Varattupallam was rainfall 2 mm
  on 2026-06-30 08:30; zero rainfall is a valid observed record, not missing.

This is a verified official/downloadable periodic dataset, but observations
are stale relative to the 2026-12-26 audit and must not be labeled live.

## NWDP CWC reservoir resources

The CWC reservoir dataset metadata declares public CSV/API and Daily
frequency, but inspected resources cover Odisha and Madhya Pradesh only.
Mettur and Bhavani Sagar were not verified. The 2026-2030 resource files
inspected are metadata-only/small placeholder files and do not establish new
observations.

## Read-only proof connectivity

`scripts/nwdp_erode_rainfall_probe.py` uses documented public CKAN datastore
parameters, retries, schema/timestamp/unit checks and the Erode district
filter. It was run successfully against the official NWDP service and
retrieved 15,683 matching Erode records and 5 records in the latest offset
window. Latest observation: 2026-06-30 08:30.

Mock tests do not prove live connectivity.

## Accessibility matrix

| Source | Dataset | Erode coverage | API/download | Authentication | Real data retrieved | Freshness | Status |
|---|---|---|---|---|---|---|---|
| IMD | Public API platform | Not verified | API documented | Public probes 401; requirements unclear | No | Unknown | READY/BLOCKED |
| IMD | DSP historical observations | Not verified | Manual/account data service | Registration/request | No | Unknown | READY/BLOCKED |
| CWC/NWDP | Reservoir manual daily CWC | No TN resource verified | Public CSV/API metadata | None observed | Odisha/MP files only | Not Erode | UNAVAILABLE for Erode |
| CWC RSMS | Public reservoir dashboard | Not verified | UI shell; supported API/download unknown | Unknown | No target reservoir observations | Unknown | READY/BLOCKED |
| CWC Flood Forecast | Flood portal | Not established | Undocumented routes excluded | Unknown | No | Unknown | UNAVAILABLE |
| NWDP/NWIC | Tamil Nadu daily rainfall | Erode verified | Public CKAN datastore + CSV | None used | Yes | Latest 2026-06-30 | PERIODIC/HISTORICAL_STALE |
| India-WRIS | Main portal/catalogue | Tamil Nadu/Erode not fully established | Alternative NWDP used | None for verified public CKAN | Erode rainfall via NWDP | 2026-06-30 | PERIODIC/HISTORICAL_STALE |

## External dependencies

- IMD account/API or IP/application access details for real API calls.
- CWC official RSMS/API/download contract and target reservoir station IDs.
- Verification of Mettur and Bhavani Sagar in an official Erode/Tamil Nadu
  reservoir resource.
