# SECURITY_AUDIT

## Pillow CVE-2026-137940

Audit identifier: CVE-2026-137940.

Observed installed version: Pillow 13.0.0.

Official information consulted:

- Pillow PyPI: https://pypi.org/project/pillow/
- Pillow release notes: https://pillow.readthedocs.io/en/stable/releasenotes/index.html
- NVD record page: https://nvd.nist.gov/vuln/detail/CVE-2026-137940

Pip's package index exposes Pillow 13.0.0 as the latest and 12.3.0 as an available
older release. The 2026-12-24 `pip-audit -r requirements.txt` result reported:

```text
Found 1 known vulnerability in 1 package
Name   Version ID              Fix Versions
------ ------- --------------- ------------
pillow 13.0.0 CVE-2026-137940
```

The audit reported no fix version. The Pillow release notes and PyPI pages did
not provide sufficient verified evidence for an unaffected fixed release in
this environment. No blind dependency downgrade or upgrade was made.

Status: unresolved in the available audit evidence.

## Audit command

```powershell
pip-audit -r requirements.txt
```

## Bandit

The latest code scan was run with:

```powershell
bandit -r app waterjustice scripts -q
```

No findings were reported.

## Station authority

Authoritative state-bearing CWC/India-WRIS station-register evidence was not
verified. Station assignments remain unverified.
