from __future__ import annotations

from pathlib import Path
import re
import math
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

logger = logging.getLogger(__name__)


def _chunks(text: str, size: int = 700):
    words = text.split()
    for i in range(0, len(words), size):
        yield " ".join(words[i:i + size])


def search_documents(folder: Path, query: str, top_k: int = 5):
    folder = Path(folder)
    if not folder.exists():
        return []
    documents = []
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() not in {".txt", ".pdf"}:
            continue
        if path.suffix.lower() == ".txt":
            text = path.read_text(encoding="utf-8", errors="replace")
            for chunk_number, chunk in enumerate(_chunks(text), 1):
                documents.append({"source": path.name, "page": 1, "chunk": chunk_number, "text": chunk})
        elif path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader
                reader = PdfReader(str(path))
                chunk_number = 0
                for page_number, page in enumerate(reader.pages, 1):
                    page_text = page.extract_text() or ""
                    for chunk in _chunks(page_text):
                        chunk_number += 1
                        documents.append({"source": path.name, "page": page_number, "chunk": chunk_number, "text": chunk})
            except Exception as exc:
                logger.warning("Could not ingest PDF %s: %s", path.name, exc)
    if not documents:
        return []
    vectorizer = TfidfVectorizer(lowercase=True, stop_words="english")
    matrix = vectorizer.fit_transform([d["text"] for d in documents])
    query_vector = vectorizer.transform([query])
    scores = linear_kernel(query_vector, matrix).ravel()
    order = scores.argsort()[::-1][:top_k]
    results = []
    for i in order:
        if scores[i] <= 0:
            continue
        item = dict(documents[int(i)])
        item["score"] = float(scores[i])
        item["retrieval_method"] = "hybrid_tfidf_bm25"
        results.append(item)
    return results
