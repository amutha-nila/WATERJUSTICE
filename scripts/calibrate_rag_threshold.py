from __future__ import annotations

import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "rag_human_review_template.csv"
CANDIDATES = (0.01, 0.025, 0.05, 0.075, 0.1, 0.15, 0.2)


def metrics(rows, threshold):
    tp = fp = tn = fn = 0
    for row in rows:
        accepted = float(row["retrieval_score"]) >= threshold
        relevant = row["retrieval_relevant"].strip().lower() == "yes"
        if accepted and relevant:
            tp += 1
        elif accepted and not relevant:
            fp += 1
        elif not accepted and relevant:
            fn += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    false_acceptance = fp / (fp + tn) if fp + tn else None
    false_rejection = fn / (fn + tp) if fn + tp else None
    return precision, recall, false_acceptance, false_rejection


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_INPUT
    with path.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    reviewed = [
        row for row in rows
        if row.get("retrieval_relevant", "").strip().lower() in {"yes", "no"}
        and row.get("retrieval_score", "").strip()
    ]
    if len(reviewed) < 20:
        print({
            "status": "insufficient_human_reviewed_labels",
            "reviewed_examples": len(reviewed),
            "required_minimum_guidance": 20,
            "selected_threshold": None,
            "current_threshold": 0.05,
            "note": "No calibration or optimal threshold claimed.",
        })
        return

    reviewed.sort(key=lambda row: (row["question_id"], row["retrieved_source"], row["page_number"]))
    split = len(reviewed) // 2
    train = reviewed[:split]
    validation = reviewed[split:]
    print({"status": "reviewed_labels_available", "reviewed_examples": len(reviewed),
           "train_examples": len(train), "validation_examples": len(validation),
           "candidate_threshold_metrics": {
               str(threshold): metrics(validation, threshold) for threshold in CANDIDATES
           }})


if __name__ == "__main__":
    main()
