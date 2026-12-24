# Security

- Keep secrets in environment variables or deployment secret stores.
- `.env` must not be committed.
- CORS origins are restricted with `CORS_ORIGINS`.
- MCP and agent operations are read-only/deterministic and must not receive shell or SQL commands.
- Uploaded documents are untrusted and must be size/type validated before ingestion.
- Run Bandit and pip-audit in a trusted environment before deployment.
