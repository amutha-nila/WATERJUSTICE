import os

import pytest

from waterjustice.rag import OpenAICompatibleProvider


@pytest.mark.live_provider
def test_opt_in_live_provider_smoke():
    if os.getenv("WATERJUSTICE_LIVE_PROVIDER_SMOKE") != "1":
        pytest.skip("Live provider smoke test not explicitly enabled.")
    required = ("OPENAI_API_KEY", "WATERJUSTICE_LLM_MODEL", "OPENAI_BASE_URL")
    if any(not os.getenv(name) for name in required):
        pytest.skip("Live provider credentials/configuration are incomplete.")

    provider = OpenAICompatibleProvider(
        os.environ["OPENAI_API_KEY"],
        os.environ["WATERJUSTICE_LLM_MODEL"],
        os.environ["OPENAI_BASE_URL"],
        timeout=(5.0, 15.0),
        max_attempts=1,
    )
    content = provider.generate([
        {"role": "user", "content": "Reply with the single word: acknowledged."}
    ])
    assert isinstance(content, str)
    assert content.strip()
