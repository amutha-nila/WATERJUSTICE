# RAG Human Evaluation Guide

The existing 27-question inventory and `scripts/rag_review_template.py` are prepared for human review. Human relevance/correctness fields must remain blank until review. Do not treat system output or automated citation checks as human labels.

Run:

`python scripts/rag_review_template.py`

The template is written to `data/rag_human_review_template.csv`. In the final generation run: 27 questions and 135 retrieved-passage rows were produced, with all 27 question IDs represented. Reviewers should independently assess retrieval relevance, factual correctness/support, and citation correctness.

Automated status: `python scripts/rag_evaluate.py data/rag_human_review_template.csv` reports not evaluated until human fields are complete; it calculated no metrics for the blank review template.

Real Ollama: 5/5 repeated answerable E2E runs succeeded on 2026-12-27 with `Qwen2.5-Coder:latest` after deterministic sampling (temperature 0, seed 0). Unsupported/unavailable/timeout scenarios require separate real-environment checks and are not claimed complete solely from mocked tests.

