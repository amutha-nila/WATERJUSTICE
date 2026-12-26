# Official Data Source Audit

## IMD API access audit - 2026-12-26

Official API documentation is public at
https://api.imd.gov.in/public/api_reference.html. The official account portal
states government organization registrations require an official email ending
in approved government/institution domains and a CAPTCHA.

Unauthenticated probes for documented `/api/v1/district_rainfall`,
`/api/v1/current_wx`, `/api/v1/cityforecast` and
`/api/v1/cityforecast_mapping` endpoints returned HTTP 401. The project has
not obtained an account/API credential and cannot establish a public or
Erode-specific API access method.

No real Erode IMD observations were retrieved. A credential-ready IMD client,
SQLite schema, validation/freshness module, API status/observation endpoints
and dashboard blocked status are included. Mock tests do not prove live access.

## NWDP telemetry production ingestion - 2026-12-26

The verified public Erode telemetry CKAN resource now has an SQLite-backed,
idempotent ingestion implementation. Source-local timestamps are recorded and
normalized to UTC. API and dashboard endpoints expose stored station
observations and freshness.

Real public smoke ingestion: 1,039 records, 11 pages, 1,039 inserted on first
run. Newest: 2026-12-21 15:30 UTC (2026-12-21 21:00 Asia/Kolkata); lag:
122.38 hours; status RECENT. Thresholds: LIVE <=24h, RECENT <=168h, otherwise
STALE. These thresholds do not establish a proven recurring update cadence.

## NWDP rainfall freshness follow-up - 2026-12-26

The Tamil Nadu telemetry hourly rainfall 2026-2030 resource
`21b02519-f3d3-409d-a091-94332d848a8e` was queried through the public CKAN
datastore. A complete District=Erode pagination scan found 1,039 records.
The actual maximum observation timestamp was 2026-12-21 21:00; stations
included Bhavanisagar Dam, Kalingarayan Anicut and LBP Quarters Campus.

This is fresher than the manual dataset's 2026-06-30 maximum, but is stale
relative to 2026-12-26 and must not be labeled live. Metadata modification on
2026-12-26 is not itself evidence that observations are recent.

## 2026-12-26 comprehensive connectivity audit

See [OFFICIAL_LIVE_DATA_CONNECTIVITY_REPORT.md](OFFICIAL_LIVE_DATA_CONNECTIVITY_REPORT.md).

Verified public NWDP/NWIC connectivity:

- Tamil Nadu manual daily rainfall CKAN datastore resource
  `973b5220-5327-4a90-a276-2ce0904f5674` is public and retrievable.
- District=Erode returns 15,683 records in the 2025-2026 resource.
- Verified latest records extend to 2026-06-30 08:30.
- This is periodic/historical data and was stale as of 2026-12-26; it must not
  be displayed as live.

IMD public API probes for documented endpoints returned HTTP 401 without
credentials/access; no Erode observations or live status is claimed.

CWC NWDP reservoir resources inspected cover Odisha and Madhya Pradesh, not
verified Tamil Nadu/Mettur/Bhavani Sagar coverage. CWC RSMS public dashboard
was reachable but usable target reservoir observations/API/download options
were not established.

## CWC live integration investigation - 2026-12-26

### Official URLs investigated

- https://cwc.gov.in/
- https://ffs.india-water.gov.in/

### Access result

The CWC official website is reachable. The official Flood Forecast service
is also reachable and contains river/reservoir site, flood forecast and
hydrograph-oriented application UI. Its public application bundle references
portal backend route prefixes, but no official public API documentation,
download contract, authentication procedure, update schedule, station
registry, or target reservoir station identifiers for Mettur and Bhavani
Sagar were established.

The application bundle inspected during this investigation did not contain
Mettur or Bhavani Sagar names. No CWC reservoir observation request was made
to an unverified or undocumented backend route, because guessing routes or
station IDs would not constitute a reliable official integration.

### Reservoir status

- Mettur: no official live observations retrieved.
- Bhavani Sagar: no official live observations retrieved.
- Third-party compilation: station metadata named `Mettur Reservoir`
  (`0024-SRDCWC`) and `Bhavani Sagar Dam` (`0025-SRDCWC`), but those names,
  codes and observations are from the third-party CWC-derived compilation,
  not verified live CWC feeds.
- State-level station identity is not independently established by the
  third-party station file, which has no state field.

### Integration status

**READY/BLOCKED**, not LIVE. No official CWC live adapter was implemented
because no verified machine-readable official reservoir interface, station
identity contract and response schema were available. No live, synthetic or
estimated reservoir values are claimed.

## IMD release investigation - 2026-12-26

### Official URLs investigated

- https://mausam.imd.gov.in/
- https://mausam.imd.gov.in/responsive/rainfallinformation.php
- https://dsp.imdpune.gov.in/
- https://dsp.imdpune.gov.in/home_freedataaccess.php
- https://dsp.imdpune.gov.in/home_ogd_rainfall.php

### Access result

The IMD Data Service Portal describes account registration/login and a
manual/account-based process for procurement of historical observations.
The "Free Data Access" rainfall page contains All India monthly and seasonal
rainfall series and an official regional selector; the verified response
examined in this environment is aggregate regional rainfall (for example
Peninsular India), not station observations identifiable as Erode.

No stable, documented, unauthenticated Erode-specific observation endpoint,
station list, machine-readable response schema, timestamp/unit contract, or
automated download interface was verified. The portal's historical
observation data request procedure requires registration and may involve
payment/approval.

### Integration status

**READY/BLOCKED**, not LIVE. No IMD adapter or synthetic/assumed rainfall
records were added because the available verified interface cannot establish
Erode-relevant observations. A future adapter should only be implemented after
the official interface, station identifiers/geographic metadata, timestamp,
timezone, units, response format, update frequency, terms and authentication
are documented and tested.

No real rainfall observations were retrieved by an official Erode-specific
interface. No live-source success or live Erode coverage is claimed.

## Release verification (2026-12-26)

The source checks below distinguish public documentation from verified
machine-readable access. Public portal availability does not by itself establish
that an adapter or dataset is usable.

### IMD

- Public rainfall and MAUSAM pages are accessible.
- IMD's data-service portal describes registration/account login for
  procurement of historical observations and lists the
  `data.service@imd.gov.in` contact and station availability/cost procedures.
- No unauthenticated, verified, Erode-specific historical observation download
  endpoint or response schema was established during this release check.
- Climate/free/open series may be available, but Erode relevance and the exact
  download format require page-specific verification before adapter
  implementation.
- Blocker: account/data request and delivery terms; do not represent portal
  pages or gridded/free products as a live adapter without a reproducible
  verified download.

### CWC

- The official CWC website is accessible, but no stable public Erode reservoir
  observations API or downloadable interface was verified for Mettur or Bhavani
  Sagar during this release check.
- The repository's 226 MB `data/raw/daily.parquet` and station metadata are a
  third-party CWC-derived compilation, not an official live CWC API.
- Blocker: verified official interface, station/state register, terms, schema,
  update cadence, and Erode station authorization.

### India-WRIS

- The public portal URL could not be retrieved through the available web
  transport (DNS/TLS/transport failure).
- No verified API, stable download URL, authentication procedure, response
  schema, or Erode coverage was established.
- Blocker: portal accessibility and documented machine-readable interface.

## CWC-derived third-party compilation

- Owner/authority: CWC observations republished by diagram-chasing.
- URL: https://github.com/diagram-chasing/cwc-flood-forecasts/blob/main/DATA.md
- Coverage: compilation, not verified state-specific official register.
- Update frequency: unknown/current repository documentation.
- Format: CSV station metadata and Parquet observations.
- Schema: station code, variable, unit, date, min/mean/max/sum/n_obs.
- Units: variable-specific; some units null.
- Downloaded period: 1900-06-15 to 2026-10-27.
- Limitation: third-party compilation, not live CWC API or authoritative state register.

## India-WRIS

- Owner: Government of India/India-WRIS.
- URL: https://indiawris.gov.in/wris/#/
- Access: dynamic web portal; no stable verified machine-readable download URL.
- Status: not integrated as a downloaded dataset/API.

## Census of India

- Owner: Census of India.
- URL: https://censusindia.gov.in/census.website/data/census-tables
- Access: tables portal; exact downloadable administrative population file and join method not verified.
- Status: not integrated.

## CGWB

- URL investigated: https://cgwb.gov.in/ground-water-data
- Result: not accessible as a verified direct data URL in this environment (404 through web fetch).
- Status: not integrated.

## IMD

- URL: https://mausam.imd.gov.in/
- Access: web portal; no verified direct Tamil Nadu machine-readable rainfall dataset/download URL.
- Status: not integrated.

## TWAD Board

- URL: https://twadboard.tn.gov.in/
- Access: web portal; no verified scheme operational/download dataset.
- Status: not integrated.

## Tamil Nadu Erode DDMP

- Owner: Erode District Administration/Government of Tamil Nadu.
- URL: https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
- Format: PDF.
- Coverage: Erode scheme coverage extract, printed pages 176–179.
- Status: 5-row project extract only; design capacity is not current operational supply.

## data.gov.in

- A checked district census catalogue URL returned HTTP 403 through the web fetcher.
- No dataset was downloaded or integrated from data.gov.in.
