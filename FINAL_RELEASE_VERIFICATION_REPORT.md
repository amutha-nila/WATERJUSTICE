# Final Release Verification Report

## Completed work

- Fixed Ollama RAG evidence interpolation: the evidence-containing user prompt had `{evidence}` in a non-f-string segment, so literal `{evidence}` reached the provider instead of retrieved passages.
- Ollama RAG runs are deterministic with temperature 0 and seed 0; 5/5 repeated real local runs succeeded on 2026-12-27. Ollama unavailable/timeout/malformed behavior remains covered by deterministic tests/fallback code.
- Human review CSV generated successfully: 27 questions, 135 rows, all 27 question IDs represented.
- NWDP real recheck retrieved 1,041 seen, 0 inserted, 0 rejected, 1,041 duplicates; latest actual observation 2026-12-26 09:30 UTC; retrieval 2026-12-27 10:17 UTC; RECENT.
- Reservoir bulletin recheck retrieved Mettur/Bhavani Sagar; source date 2026-12-26; 0 inserts because already persisted.
- Full pytest: 76 passed, 1 skipped.
- Bandit: no findings.
- `git diff --check`: passed.
- Clean extracted ZIP compiled successfully.
- Local API startup and `/health` smoke test succeeded.

## Failed/blocked checks

- Docker runtime: BLOCKED; Docker Desktop Linux engine pipe unavailable.
- IMD/OGD: BLOCKED pending legitimate credentials/access.
- Ollama genuine E2E: 5/5 repeated answerable runs succeeded after deterministic sampling was configured. Other scenarios remain covered by tests and should be expanded in real-environment runs.

## Security

- Isolated project requirements audit: 1 finding, Pillow 13.0.0 CVE-2026-137940, no fix version reported.
- No Pillow Image/PIL/ImageMath usage was found in repository source.
- Environment-wide 290 findings are not project-requirements evidence.

## Release

- ZIP: `WATERJUSTICE_release.zip`
- Size: 233336554 bytes
- SHA-256 is published separately for the final archive (the archived copy does not self-reference its own checksum).
- `.git`, `.env`, caches, virtual environments and temporary audit environments were excluded.
- Clean extraction and `compileall` succeeded. Fresh dependency installation was not verified beyond isolated audit environment setup.

## Human tasks

- Human RAG judgments/reviewer comments remain blank and require reviewer completion.
- IMD credentials/IP approval and OGD API key/resource verification remain external actions.
