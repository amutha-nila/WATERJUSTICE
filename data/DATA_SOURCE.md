# Data source and provenance register

## CWC hydrological observations
- Underlying agency: Central Water Commission, Government of India.
- Compilation: https://github.com/diagram-chasing/cwc-flood-forecasts
- Data dictionary / caveats: https://github.com/diagram-chasing/cwc-flood-forecasts/blob/main/DATA.md
- Station metadata: https://raw.githubusercontent.com/diagram-chasing/cwc-flood-forecasts/main/data/stations.csv
- Daily data: https://diagram-chasing.github.io/cwc-flood-forecasts/daily.parquet
- Not a live feed. Review source licence, sentinel values, unit mapping and station-specific datum issues.

## Erode district scheme coverage
- Official document: Erode District Disaster Management Plan 2025–2026.
- URL: https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
- Extracted scheme descriptions: printed pages 176–179 (PDF pages 184–187).
- Local structured extract: `data/inputs/tamil_nadu_scheme_coverage.csv`.
- The extract contains named scheme coverage groups and reported design supply values. It is not a complete habitation-level list, household delivery history, population dataset, or present allocatable supply record.

## Availability and limitations

See `docs/DATASET_AVAILABILITY.md` (availability report) and `data/source_registry.csv`.

Identified official portals include Census of India census tables, India-WRIS,
CGWB Ground Water Data, IMD MAUSAM and TWAD Board. No direct verified
population, groundwater, reservoir or water-supply records were integrated
without a stable downloadable file/schema. No current operational supply or
shortage is claimed from design capacity or portal presence alone.
