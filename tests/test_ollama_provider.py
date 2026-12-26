import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from waterjustice.rag import MalformedProviderResponse, OllamaCompatibleProvider


class Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_ollama_mock_success():
    provider = OllamaCompatibleProvider("qwen2.5-coder:latest", post=lambda *a, **k: Response({"response": "WATERJUSTICE OK"}))
    assert provider.generate("test") == "WATERJUSTICE OK"


def test_ollama_mock_malformed():
    provider = OllamaCompatibleProvider("qwen2.5-coder:latest", post=lambda *a, **k: Response({"response": ""}))
    try:
        provider.generate("test")
        assert False
    except MalformedProviderResponse:
        pass
