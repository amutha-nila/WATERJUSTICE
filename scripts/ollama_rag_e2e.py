import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from waterjustice.rag import llm_grounded_answer


os.environ.setdefault("OLLAMA_MODEL", "Qwen2.5-Coder:latest")
os.environ.setdefault("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
os.environ.setdefault("OLLAMA_TIMEOUT_SECONDS", "180")

result = llm_grounded_answer(
    ROOT / "data" / "documents",
    "What source is stated for 46 Pudur scheme?",
    top_k=3,
)
print(result["mode"])
print(result["answer_status"])
print(result.get("answer"))
