# End-to-End Test Report

## Workflow status

The live API exposed 5 community registry records and the MCP client invoked
community, requirement and allocation tools successfully.

Verified safeguards:

- Population is not bundled for registry records.
- Operational supply is not bundled/verified.
- Scheme design quantities are not treated as current allocatable supply.
- Unknown MCP coverage IDs return tool errors.
- Allocation scenarios are labeled as hypothetical.

## Missing/unavailable checks

- Missing population: requirement disabled for registry records.
- Missing operational supply: shortage/allocation not promoted to verified.
- Estimated vs verified: requirement and scenario values remain labeled estimated/hypothetical.
- Unknown resource connections: network data remains template-only.
- Forecast coverage: unavailable stations/targets are not statewide claims.
- Invalid inputs: Pydantic/MCP/core validation rejects unsupported values.

## Blockers

No population or current delivery dataset was downloaded and validated.
No complete habitation roster or verified hydraulic network was supplied.
