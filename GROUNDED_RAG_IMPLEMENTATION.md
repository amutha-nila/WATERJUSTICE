# Grounded RAG Implementation

## Current architecture

- Retrieval: TF-IDF over TXT/PDF passages.
- PDF: official 417-page document is indexed directly; page numbers are
  preserved from `PdfReader`.
- TXT: existing project evidence summary remains supplementary.
- LLM: optional OpenAI-compatible HTTP interface.

No LLM is invoked without `OPENAI_API_KEY`, `WATERJUSTICE_LLM_MODEL`, and
`OPENAI_BASE_URL`. No API key is hardcoded or logged.

The configured interface retrieves passages first, sends them as evidence,
requires abstention for insufficient evidence and requires source/page
citations. Provider failure falls back to retrieval-only output.

## Status

No API key/model configuration was available in the verified environment.
Therefore no LLM-generated answer or model-performance result is claimed.
Retrieval-only mode is operational and explicitly states that LLM generation is unavailable.
