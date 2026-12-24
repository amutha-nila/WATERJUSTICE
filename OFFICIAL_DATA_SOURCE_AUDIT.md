# Official Data Source Audit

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
