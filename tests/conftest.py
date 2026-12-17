from collections.abc import Iterator

import pytest

from telco_agent.config import Settings, get_settings


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Give every test a dummy key and point the OpenAI SDK at an unroutable URL.

    Tests must never reach the real OpenAI API; an accidental client call fails fast here.
    Settings ignore the developer's `.env`, so tests see only the variables set below.
    """
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("OPENAI_API_KEY", "test-dummy-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://localhost:9")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_ANALYSIS_REASONING_EFFORT", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
