from pathlib import Path

from waterjustice.retrieval import search_documents
from waterjustice.rag import grounded_retrieval_answer, llm_grounded_answer


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "data" / "documents"


def test_official_pdf_is_indexed_with_page():
    results = search_documents(DOCS, "46 Pudur Parisalthurai 1.76 MLD", top_k=5)
    pdf_results = [r for r in results if r["source"] == "erode_ddmp_2025_26.pdf"]
    assert pdf_results
    assert 184 in {r["page"] for r in pdf_results}


def test_retrieval_only_grounded_response_abstains_from_llm():
    response = grounded_retrieval_answer(DOCS, "current daily delivered supply for 46 Pudur", top_k=3)
    assert response["answer"] is None
    assert "LLM generation unavailable" in response["answer_status"]


def test_llm_interface_does_not_crash_without_configuration(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("WATERJUSTICE_LLM_MODEL", raising=False)
    response = llm_grounded_answer(DOCS, "46 Pudur source", top_k=3)
    assert response["answer"] is None
