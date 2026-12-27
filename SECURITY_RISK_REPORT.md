# Security Risk Report

## Pillow/CVE-2026-137940

- Project-requirements audit in an isolated environment resolved **Pillow 13.0.0**; `pip-audit -r requirements.txt` reports CVE-2026-137940 and no fix version.
- The earlier development-environment observation was Pillow 11.3.0; that is not the project requirements audit result and must not be conflated with the project dependency set.
- Pillow is transitive to the direct `streamlit` dependency in the isolated resolution observed (no direct Pillow requirement exists in `requirements.txt`).
- Repository ImageMath divide/modulo usage was not found in a targeted source audit.
- No repository `PIL`, `Pillow`, `ImageMath`, or `Image.open` application usage was found.
- Residual risk: no patched release is reported in the audit; do not claim the CVE is fixed. Monitor upstream and avoid untrusted TIFF/image processing reaching ImageMath operations.

## Tool findings

- Bandit: no findings reported.
- Environment-wide `pip-audit`: 290 findings across 21 installed packages was observed, but it was not used as project remediation evidence.
- Project requirements audit: 1 finding, Pillow/CVE-2026-137940.

