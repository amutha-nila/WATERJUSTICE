# LLM Provider Implementation Report

## Scope

WATERJUSTICE now has an optional provider-independent integration for
OpenAI-compatible chat-completions endpoints. The existing retrieval-only
implementation remains the safe fallback.

## Configuration

Only these environment variables are used:

- `OPENAI_API_KEY`
- `WATERJUSTICE_LLM_MODEL`
- `OPENAI_BASE_URL`

No credential or provider response is logged. Provider exceptions are converted
to generic fallback statuses; API keys are not included in those statuses.

## Behavior

- Official PDF/TXT evidence is retrieved before provider generation.
- Retrieved source, page, chunk and passage text are sent to the provider.
- The provider prompt requires JSON, supplied-evidence-only answers,
  explicit abstention and exact source/page citations.
- Provider citations are checked against retrieved source/page metadata.
- Invalid citations, malformed/missing provider responses, HTTP failures,
  request failures and timeouts fall back to retrieval-only responses.
- Missing or invalid provider configuration falls back without a provider call.
- Design capacity is not treated as delivered or allocatable supply by the
  generation instructions. The implementation does not infer population,
  delivery or hydraulic connections.
- API and MCP evidence questions use the same `llm_grounded_answer` RAG
  interface.
- Retrieved passages are treated as untrusted data in the prompt, and embedded
  instructions, role changes, secret-disclosure requests and prompt overrides
  are to be ignored.
- Unsupported-topic handling does not rely on a keyword blocklist. Provider
  generation is gated by a minimum relevance score in retrieved evidence,
  allowing legitimate water questions containing potentially misleading words.
- `MIN_RELEVANCE_SCORE` is currently `0.05`. It is a provisional application
  gate, not an empirically validated threshold.

## Retrieval score and relevance gate

`search_documents()` constructs TF-IDF vectors for document chunks and the
query, then uses `linear_kernel(query_vector, document_matrix)` and retains
positive scores for the top-k chunks. The stored score is cosine similarity
for normalized TF-IDF vectors (with the caveat that no separate empirical
evaluation is claimed). `llm_grounded_answer()` rejects evidence whose maximum
returned score is below 0.05. This threshold is not validated and may reject
relevant passages or admit weak ones. Keyword overlap is not treated as the
main evidence-quality mechanism.

## Endpoint handling

`OPENAI_BASE_URL` must be an absolute HTTP(S) URL. URL userinfo, query strings
and fragments are rejected. A base ending in `/chat/completions` is used as-is;
other configured bases receive `/chat/completions`. The request timeout is fixed
at 30 seconds.

## Verification status

The final targeted PDF-RAG test module passed 21 tests in 181.89 seconds.
The final repository-wide run passed 37 tests in 185.63 seconds.

`git diff --check` passed with no output.

Provider tests use mocked `requests.post` responses and are not real LLM calls.
They cover successful mocked JSON, timeout, HTTP failure, malformed JSON,
missing response structure, no evidence, unsupported questions,
prompt-injection-containing evidence, misleading words in legitimate water
questions, weak/unrelated evidence, missing and malformed citations,
fabricated citations, unexpected provider exceptions and missing configuration.
The unexpected-exception test verifies that a sensitive provider exception is
not returned or chained, and that unexpected failures are surfaced as a
sanitized programming/provider failure rather than silently converted to a
successful retrieval-only result.

Citation source/page checks are metadata validation against retrieved passages.
The implementation does not claim that these checks establish factual
correctness of a generated answer.

No live-provider call or live-provider verification is claimed. No API key,
generated answer, evaluation score or successful live-provider test was
fabricated. Real provider verification requires deliberately configured
credentials and endpoint access outside these mocked tests.

## Remaining limitations

- Provider factual grounding is prompt- and citation-validation-based; factual
  accuracy and citation support in answer text are not independently verified.
- Retrieval relevance uses the existing TF-IDF score with an application
  threshold of 0.05; the threshold is provisional and unvalidated, and
  retrieval is not semantic evidence verification.
- The broad unexpected-exception boundary is intentionally not a fallback:
  unexpected provider/programming failures are raised as a sanitized
  `Unexpected provider failure.` so internal details are not exposed.
- Live endpoint, authentication, rate-limit and provider-specific behavior
  remain to be verified with authorized real credentials and access.

## Implemented in final hardening

- Structured provider claims and claim-level source/page support are required;
  claim support is checked with deterministic overlap against cited retrieved
  passages. This is a limited check, not proof of complete semantic correctness.
- Unsupported claims are rejected; fully unsupported answers abstain and
  mixed answers retain supported claims as partial answers.
- Human-review template and evaluation/calibration scripts were added.
  The template was generated from actual retrieval; all human judgment fields
  remain blank. No metrics were calculated without completed human labels.
- Provider retries are bounded and apply only to timeout/429/5xx categories;
  authentication and authorization statuses are not retried. 401/403/429/5xx
  handling and malformed/oversized responses have mocked coverage.
- Live smoke test is opt-in with `WATERJUSTICE_LIVE_PROVIDER_SMOKE=1` and
  skips safely unless credentials and model/base URL are configured.
- Retrieval-only, API/MCP and claim-verification behavior are covered by mocked
  and local tests.

## Workflow commands

- Human-review template:
  `python scripts/rag_review_template.py`
- Evaluation after human labels are completed:
  `python scripts/rag_evaluate.py data/rag_human_review_template.csv`
- Threshold calibration after relevance labels are completed:
  `python scripts/calibrate_rag_threshold.py data/rag_human_review_template.csv`
- Live smoke test only with explicit opt-in and configured credentials:
  `WATERJUSTICE_LIVE_PROVIDER_SMOKE=1 python -m pytest tests/test_live_provider_smoke.py -q`

No live-provider result is claimed. No human-review labels or calibration
metrics were fabricated.
