# Release Status - 2026-12-26

## Verified locally

- Full pytest suite: 56 passed, 1 skipped.
- Docker Compose configuration: valid.
- GitHub remote connectivity and push dry-run: successful.
- Application does not require an LLM key for startup or retrieval-only use.
- Official-source audit was updated from live public-page checks.

## External blockers

### IMD official API

- Official API reference is public, but documented unauthenticated
  district-rainfall/current-weather/city/city-mapping requests returned 401.
- Official account registration requires an approved official-email domain and
  CAPTCHA; exact API-key/bearer/IP approval requirements must be confirmed
  after registration.
- No real Erode IMD observation was retrieved. Credential-ready code and mocks
  exist; status is BLOCKED/UNAVAILABLE, not LIVE.

### NWDP rainfall freshness

- Production telemetry ingestion persists the public Erode dataset in SQLite
  and exposes freshness/observations through API and dashboard.
- Real smoke ingestion stored 1,039 records. Newest observation:
  2026-12-21 15:30 UTC (2026-12-21 21:00 Asia/Kolkata). Classified RECENT
  under transparent thresholds (LIVE 24h, RECENT 168h), not LIVE.
- The manual Tamil Nadu rainfall resource has verified Erode observations
  through 2026-06-30 08:30.
- The newer Tamil Nadu telemetry hourly rainfall resource has verified Erode
  observations through 2026-12-21 21:00 for Bhavanisagar Dam, Kalingarayan
  Anicut and LBP Quarters Campus.
- Neither is live at the 2026-12-26 audit: the telemetry observations are
  approximately five days old and no regular update cadence is established.
- Public CKAN querying is technically feasible for periodic/failed-stale
  ingestion, but regular periodic update behavior must be proven from repeated
  observations rather than metadata modification alone.

### Comprehensive official-source audit

See `OFFICIAL_LIVE_DATA_CONNECTIVITY_REPORT.md`.

- NWDP/NWIC public Tamil Nadu rainfall datastore is usable and Erode records
  were retrieved, but the latest verified observations were 2026-06-30 08:30
  and are therefore historical/stale, not live.
- IMD public API probes for documented endpoints returned HTTP 401; account,
  API/application or IP access requirements remain external dependencies.
- CWC NWDP reservoir resources inspected cover Odisha and Madhya Pradesh, not
  verified Mettur/Bhavani Sagar Tamil Nadu coverage.
- CWC RSMS public dashboard reached its application shell, but supported
  target-reservoir observations/download/API access was not established.

### Docker

Docker Compose is installed and its configuration is valid, but no Docker
daemon or Docker Desktop executable is available to this release environment.
The exact error is: Docker daemon pipe
`npipe:////./pipe/dockerDesktopLinuxEngine` is unavailable.

Container build/start and in-container runtime verification remain blocked in
this environment.

### IMD

The public IMD and IMD Data Service portal pages are reachable. The portal
describes account/registration and payment/request procedures for historical
observation data. The official free rainfall page provides All India/regional
monthly and seasonal rainfall; the verified regional response is aggregate,
not identifiable Erode station observation data.

No unauthenticated, reproducible Erode-specific download endpoint, station
list/geographic metadata, or verified response schema was established, so no
live adapter is claimed and no adapter was invented. Status: **READY/BLOCKED**.

### CWC

The official CWC site is reachable. No verified official public Mettur or
Bhavani Sagar observations interface was established. The official Flood
Forecast portal is reachable and has river/reservoir UI, but no documented
public reservoir API, response contract, station registry or target reservoir
station identifiers were established. Status: **READY/BLOCKED**.

The bundled 226 MB Parquet and station metadata are third-party CWC-derived
compilation and are not represented as live CWC. Third-party metadata names
Mettur Reservoir and Bhavani Sagar Dam, but this is not verified official live
station identity.

### India-WRIS

The portal URL could not be retrieved by the available web transport
(DNS/TLS/transport failure). No verified API/download/authentication/schema
or Erode coverage was established.

## Human and credential validation

No real LLM API key was supplied, so live generation is not verified.
The RAG human-review fields remain externally reviewed work and must not be
interpreted as completed judgments.
