from __future__ import annotations

from pathlib import Path

from .retrieval import search_documents


def grounded_retrieval_answer(folder: Path, query: str, top_k: int = 5) -> dict:
    """Retrieval-grounded response without inventing an LLM-generated answer.

    A configured generative provider can later be added behind this interface.
    Until then, results are evidence passages only and the system is explicit
    that no LLM answer was generated.
    """
    passages = search_documents(folder, query, top_k=top_k)
    return {
        "query": query,
        "mode": "retrieval_only",
        "answer": None,
        "answer_status": "LLM generation unavailable; evidence passages are returned only.",
        "citations": [
            {
                "source": p["source"],
                "page": p["page"],
                "chunk": p["chunk"],
                "text": p["text"],
                "relevance_score": p["score"],
            }
            for p in passages
        ],
    }


def llm_grounded_answer(folder: Path, query: str, top_k: int = 5) -> dict:
    """Return retrieval evidence or a configured LLM answer.

    No provider is invoked unless both an API key and model are explicitly
    configured. No credentials are read or logged.
    """
    import os

    result = grounded_retrieval_answer(folder, query, top_k)
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("WATERJUSTICE_LLM_MODEL")
    endpoint = os.getenv("OPENAI_BASE_URL")
    if not api_key or not model:
        return result
    if not endpoint:
        return result
    if not result["citations"]:
        return {**result, "answer_status": "Insufficient evidence; abstained."}
    # Provider calls intentionally require an explicit OpenAI-compatible endpoint.
    try:
        import requests
        evidence = "\n\n".join(
            f"[{c['source']} page {c['page']}]: {c['text']}" for c in result["citations"]
        )
        prompt = (
            "Answer only from the evidence below. If evidence is insufficient, "
            "abstain explicitly. Cite source title and PDF page. Do not infer "
            "population, delivered supply or hydraulic facts.\n\nEvidence:\n" + evidence
        )
        response = requests.post(
            endpoint,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": prompt + "\n\nQuestion: " + query}],
                  "temperature": 0},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        answer = payload["choices"][0]["message"]["content"]
        return {**result, "mode": "llm_grounded", "answer": answer,
                "answer_status": "Generated only with configured provider; verify citations."}
    except Exception as exc:
        return {**result, "answer": None,
                "answer_status": f"LLM request unavailable ({type(exc).__name__}); retrieval evidence retained."}
