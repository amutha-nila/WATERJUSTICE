from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "rag_human_review_template.csv"


def normalized(value: str) -> str:
    return value.strip().lower()


def evaluate(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))

    human_fields = (
        "retrieval_relevant", "answer_factually_supported", "citation_correct",
        "question_answerable_from_document", "expected_answer_or_abstention",
        "expected_supporting_source_page",
    )
    missing = sum(any(not normalized(row.get(field, "")) for field in human_fields) for row in rows)
    if missing:
        return {
            "evaluated": False,
            "denominator_rows": len(rows),
            "missing_or_incomplete_rows": missing,
            "reason": "Human-review fields are incomplete; no metrics calculated.",
        }

    by_question = defaultdict(list)
    for row in rows:
        by_question[row["question_id"]].append(row)

    precision_numerator = sum(normalized(row["retrieval_relevant"]) == "yes" for row in rows)
    relevance_denominator = len(rows)
    citation_correct = sum(normalized(row["citation_correct"]) == "yes" for row in rows)
    result = {
        "evaluated": True,
        "denominator_rows": len(rows),
        "question_count": len(by_question),
        "retrieval_precision_at_retrieved_rows": precision_numerator / relevance_denominator if relevance_denominator else None,
        "citation_precision": citation_correct / relevance_denominator if relevance_denominator else None,
        "missing_or_incomplete_rows": 0,
    }
    reciprocal_ranks = []
    for question_id, question_rows in by_question.items():
        relevant = [row for row in question_rows if normalized(row["retrieval_relevant"]) == "yes"]
        if relevant:
            ranks = [int(row["retrieval_rank"]) for row in relevant if row.get("retrieval_rank", "").isdigit()]
            if ranks:
                reciprocal_ranks.append(1 / min(ranks))
    result["mrr"] = sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else None

    system_outputs = [row for row in rows if normalized(row.get("system_answer_or_abstention", ""))]
    abstention_pairs = []
    for row in system_outputs:
        expected_abstain = "abstain" in normalized(row["expected_answer_or_abstention"])
        system_abstain = "abstain" in normalized(row["system_answer_or_abstention"])
        abstention_pairs.append(expected_abstain == system_abstain)
    result["abstention_accuracy"] = (
        sum(abstention_pairs) / len(abstention_pairs) if abstention_pairs else None
    )
    result["abstention_accuracy_denominator"] = len(abstention_pairs)

    claim_support_values = [
        float(row["claim_support_rate_review"]) for row in rows
        if row.get("claim_support_rate_review", "").strip()
    ]
    unsupported_values = [
        float(row["unsupported_claim_rate_review"]) for row in rows
        if row.get("unsupported_claim_rate_review", "").strip()
    ]
    result["claim_support_rate"] = (
        sum(claim_support_values) / len(claim_support_values) if claim_support_values else None
    )
    result["unsupported_claim_rate"] = (
        sum(unsupported_values) / len(unsupported_values) if unsupported_values else None
    )
    answer_correct = [normalized(row["human_reviewed_answer_correct"]) for row in rows
                      if normalized(row.get("human_reviewed_answer_correct", ""))]
    result["human_reviewed_answer_correctness"] = (
        sum(value == "yes" for value in answer_correct) / len(answer_correct) if answer_correct else None
    )
    return result


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    print(evaluate(path))


if __name__ == "__main__":
    main()
