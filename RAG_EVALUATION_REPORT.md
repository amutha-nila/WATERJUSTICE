# RAG Evaluation Report

## Indexed documents

One indexed TXT document:

- `data/documents/erode_cwss_evidence_notes.txt`
- Derived project summary, not a replacement for the official PDF.
- Original official source:
  https://cdn.s3waas.gov.in/s3bca82e41ee7b0833588399b1fcd177c7/uploads/2025/06/2025061993.pdf
- Printed pages referenced: 176–179; approximate PDF pages: 184–187.

No PDF copy of the official document was indexed locally.

## Evaluation

Twenty retrieval questions were executed against the document. Fifteen or more
grounded questions were reviewed. The system is retrieval-only: no LLM is
configured, answer text is not generated, and citations are passage excerpts.

Observed unavailable/abstention cases include:

- current daily delivered supply
- population
- household consumption
- complete individual habitation roster
- current allocatable supply

These questions receive retrieval passages or no evidence, while the system
states LLM generation is unavailable. It does not invent facts.

## Limitation

This is TF-IDF evidence retrieval, not verified LLM-grounded RAG answer
generation. Passage support should be manually inspected; scores are relevance
scores, not factual confidence.

## Official PDF update

The 417-page official PDF was downloaded and extracted page-by-page. Retrieval
tested for "46 Pudur Parisalthurai 1.76 MLD" returned PDF page 184 in the
top results.

A 25-question labeled gold set and manual correctness judgments were not
fabricated. No retrieval relevance, answer correctness, citation correctness,
unsupported claim or abstention scores are reported.

## Test set

`data/rag_evaluation_questions.csv` contains 27 questions across direct PDF,
multi-passage, aggregate, unavailable and unsupported-assumption categories.
This is a question inventory, not a claim of source-grounded answer labels or
measured scores.
