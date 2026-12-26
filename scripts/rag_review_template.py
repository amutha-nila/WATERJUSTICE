from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from waterjustice.retrieval import search_documents


QUESTIONS = ROOT / "data" / "rag_evaluation_questions.csv"
OUTPUT = ROOT / "data" / "rag_human_review_template.csv"
DOCS = ROOT / "data" / "documents"


def main() -> None:
    with QUESTIONS.open(newline="", encoding="utf-8") as source:
        questions = list(csv.DictReader(source))

    fields = [
        "question_id", "question", "retrieved_evidence", "retrieved_source",
        "page_number", "retrieval_rank", "retrieval_score", "exact_supporting_passage",
        "system_answer_or_abstention", "system_citations",
        "question_answerable_from_document",
        "expected_answer_or_abstention", "expected_supporting_source_page",
        "retrieval_relevant", "answer_factually_supported", "citation_correct",
        "claim_support_rate_review", "unsupported_claim_rate_review",
        "human_reviewed_answer_correct", "reviewer_notes",
    ]
    with OUTPUT.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        for question in questions:
            passages = search_documents(DOCS, question["question"], top_k=5)
            for rank, passage in enumerate(passages, 1):
                writer.writerow({
                    "question_id": question["id"],
                    "question": question["question"],
                    "retrieved_evidence": passage["text"],
                    "retrieved_source": passage["source"],
                    "page_number": passage["page"],
                    "retrieval_rank": rank,
                    "retrieval_score": passage["score"],
                    "exact_supporting_passage": passage["text"],
                })


if __name__ == "__main__":
    main()
